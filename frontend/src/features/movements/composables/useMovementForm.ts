import { useForm } from '@tanstack/vue-form'

import { movementFormDefaults, movementFormSchema, type MovementContext, type MovementFormValues } from '../schemas/movement-form.schema'

export interface MovementFormOptions {
  /** The chosen item, read when the form validates (its balance changes the rules). */
  context: () => MovementContext | null
  onSubmit: (values: MovementFormValues) => void | Promise<void>
}

/** The "Nova Movimentação" form: TanStack Form with the zod schema of §6. */
export function useMovementForm(options: MovementFormOptions) {
  const schema = movementFormSchema(options.context)
  return useForm({
    defaultValues: movementFormDefaults(),
    // onChange keeps every error current; onSubmit checks again (Specs 10 and 11)
    validators: { onChange: schema, onSubmit: schema },
    onSubmit: ({ value }) => options.onSubmit(value),
  })
}

export type MovementForm = ReturnType<typeof useMovementForm>
