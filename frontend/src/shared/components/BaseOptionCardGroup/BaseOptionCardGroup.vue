<script setup lang="ts">
import { RadioGroupRoot } from 'reka-ui'
import { computed, inject, provide, reactive } from 'vue'

import { FIELD_CONTEXT } from '../BaseField/field-context'
import { OPTION_CARD_GROUP, type OptionCardSize } from './option-card-context'

export type OptionCardColumns = 1 | 2 | 3

const {
  legend,
  columns = 3,
  invalid = false,
  required = false,
  size = 'default',
} = defineProps<{
  /** Name of the group; or aria-labelledby pointing to a visible title. */
  legend?: string
  /** Columns from 768 px; below it, always one. */
  columns?: OptionCardColumns
  invalid?: boolean
  required?: boolean
  /** compact: short cards in two columns from the phone up (UI-07 §6.5). */
  size?: OptionCardSize
}>()

const model = defineModel<string | null>({ default: null })

const field = inject(FIELD_CONTEXT, null)
const disabledValues = reactive(new Set<string>())

// reka-ui changes the value as the focus moves with the arrows: a disabled card
// gets the focus but never the value (docs/components/learn, reka-disabled-focusable-item)
const value = computed<string | undefined>({
  get: () => model.value ?? undefined,
  set: (next) => {
    if (next !== undefined && !disabledValues.has(next)) model.value = next
  },
})

const isInvalid = computed(() => invalid || Boolean(field?.invalid.value))

provide(OPTION_CARD_GROUP, {
  selected: computed(() => model.value),
  invalid: isInvalid,
  size: computed(() => size),
  setDisabled: (cardValue, disabled) => {
    if (disabled) disabledValues.add(cardValue)
    else disabledValues.delete(cardValue)
  },
})

const grids: Record<OptionCardColumns, string> = {
  1: 'md:grid-cols-1',
  2: 'md:grid-cols-2',
  3: 'md:grid-cols-3',
}
</script>

<template>
  <RadioGroupRoot
    v-model="value"
    :aria-label="legend"
    :aria-invalid="isInvalid || undefined"
    :required="required || Boolean(field?.required.value)"
    :aria-describedby="field?.describedBy.value"
    :class="size === 'compact' ? 'grid grid-cols-2 gap-2' : ['grid grid-cols-1 gap-3.5', grids[columns]]"
  >
    <slot />
  </RadioGroupRoot>
</template>
