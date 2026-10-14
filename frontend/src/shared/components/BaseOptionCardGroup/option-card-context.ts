import type { ComputedRef, InjectionKey } from 'vue'

/** default: the role cards (Figma 225:619); compact: the movement type cards (UI-07 §6.5). */
export type OptionCardSize = 'default' | 'compact'

/** Provided by BaseOptionCardGroup, injected by each BaseOptionCard. */
export interface OptionCardGroupContext {
  /** The selected value, so each card paints its own selected state. */
  selected: ComputedRef<string | null>
  invalid: ComputedRef<boolean>
  size: ComputedRef<OptionCardSize>
  /** A disabled card stays focusable; the group ignores its value (UI-04 §8). */
  setDisabled: (value: string, disabled: boolean) => void
}

export const OPTION_CARD_GROUP: InjectionKey<OptionCardGroupContext> = Symbol('OptionCardGroup')
