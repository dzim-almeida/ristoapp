import type { ComputedRef, InjectionKey } from 'vue'

/** Provided by BaseField, injected by the field inside it (BaseInput, BasePasswordInput...). */
export interface FieldContext {
  inputId: string
  /** Ids of the hint and the error, when present. */
  describedBy: ComputedRef<string | undefined>
  invalid: ComputedRef<boolean>
  required: ComputedRef<boolean>
}

export const FIELD_CONTEXT: InjectionKey<FieldContext> = Symbol('FieldContext')
