# `refine` estreita a saída do zod: valores de formulário usam `z.input`

- **Data:** 2026-10-01
- **Módulo:** _shared
- **Spec relacionada:** Team 05 §7.1 (cargo sem valor inicial)
- **Tipo:** armadilha

## Contexto
`role: memberRoleSchema.nullable().refine((value) => value !== null, ...)` com `type AddMemberFormValues = z.infer<typeof schema>` quebrou o `vue-tsc`: o TanStack Form recusou o schema como validador e o `handleChange(null)`.

## Aprendizado
O TypeScript infere a função do `refine` como type predicate (`value is MemberRole`), e o zod 4 usa isso para estreitar o tipo de **saída**: `z.infer` vira `role: MemberRole`, sem `null`. O formulário trabalha com o tipo de **entrada** (começa com `null`), e o TanStack Form exige que o schema aceite exatamente os valores do formulário.

## Como aplicar
Campo que começa vazio e só fica válido depois: `export type XFormValues = z.input<typeof xFormSchema>`. No envio, converta o campo para o tipo da API (`values.role as MemberRole`), já garantido pelo schema.
