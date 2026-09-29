import type { ComputedRef, InjectionKey } from 'vue'

/** Provided by BaseDropdownMenuRadioGroup, injected by each BaseDropdownMenuRadioItem. */
export interface MenuRadioGroupContext {
  /** The whole group is disabled: every item inherits it. */
  disabled: ComputedRef<boolean>
  /**
   * reka-ui changes the value even when the select is canceled, so the group
   * needs to know which values are disabled to ignore them (D2).
   */
  setItemDisabled: (value: string, disabled: boolean) => void
}

export const MENU_RADIO_GROUP: InjectionKey<MenuRadioGroupContext> = Symbol('MenuRadioGroup')
