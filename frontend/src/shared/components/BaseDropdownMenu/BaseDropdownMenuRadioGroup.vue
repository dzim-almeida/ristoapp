<script setup lang="ts">
import { DropdownMenuRadioGroup } from 'reka-ui'
import { computed, provide, reactive, useId } from 'vue'

import { MENU_RADIO_GROUP } from './menu-context'
import { menuLabelClasses } from './menu-styles'

const props = withDefaults(
  defineProps<{
    /** Group title; with the aside slot, it is the group's accessible name. */
    label: string
    /** Disables every item of the group (D2). */
    disabled?: boolean
  }>(),
  { disabled: false },
)

const model = defineModel<string>()

const labelId = useId()
const disabledValues = reactive(new Set<string>())

provide(MENU_RADIO_GROUP, {
  disabled: computed(() => props.disabled),
  setItemDisabled: (value, disabled) => {
    if (disabled) disabledValues.add(value)
    else disabledValues.delete(value)
  },
})

// A disabled group or option never changes the value, even if reka-ui emits (§10.5)
function onValueChange(value: unknown): void {
  if (typeof value !== 'string' || props.disabled || disabledValues.has(value)) return
  model.value = value
}
</script>

<template>
  <DropdownMenuRadioGroup
    :model-value="model"
    :aria-labelledby="labelId"
    @update:model-value="onValueChange"
  >
    <!-- Title and aside in one element: screen readers announce "Tema, Em breve" -->
    <div :id="labelId" :class="[menuLabelClasses, 'flex items-center justify-between gap-3']">
      <span>{{ label }}</span>
      <slot name="aside" />
    </div>
    <slot />
  </DropdownMenuRadioGroup>
</template>
