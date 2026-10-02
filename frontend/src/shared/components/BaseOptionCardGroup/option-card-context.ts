import type { ComputedRef, InjectionKey } from 'vue'

/** Provided by BaseOptionCardGroup, injected by each BaseOptionCard. */
export interface OptionCardGroupContext {
  /** The selected value, so each card paints its own selected state. */
  selected: ComputedRef<string | null>
  invalid: ComputedRef<boolean>
  /** A disabled card stays focusable; the group ignores its value (UI-04 §8). */
  setDisabled: (value: string, disabled: boolean) => void
}

export const OPTION_CARD_GROUP: InjectionKey<OptionCardGroupContext> = Symbol('OptionCardGroup')
