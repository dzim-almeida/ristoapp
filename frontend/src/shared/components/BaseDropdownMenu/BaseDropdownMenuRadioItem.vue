<script setup lang="ts">
import { Check } from '@lucide/vue'
import { DropdownMenuItemIndicator, DropdownMenuRadioItem } from 'reka-ui'
import { computed, inject, onUnmounted, watch, type Component } from 'vue'

import { MENU_RADIO_GROUP } from './menu-context'
import { menuIconClasses, menuItemClasses } from './menu-styles'

// disabled = undefined keeps "inherit from the group" (Vue casts an absent boolean prop to false)
const { value, icon, disabled = undefined } = defineProps<{
  value: string
  icon?: Component
  /** Same rule as BaseDropdownMenuItem (D2). Defaults to the group's. */
  disabled?: boolean
}>()

const group = inject(MENU_RADIO_GROUP, null)
const isDisabled = computed(() => disabled ?? group?.disabled.value ?? false)

watch(isDisabled, (current) => group?.setItemDisabled(value, current), { immediate: true })
onUnmounted(() => group?.setItemDisabled(value, false))

// Canceling keeps the menu open; the group ignores the value change (D2)
function onSelect(event: Event): void {
  if (isDisabled.value) event.preventDefault()
}
</script>

<template>
  <DropdownMenuRadioItem as-child :value="value" @select="onSelect">
    <div :aria-disabled="isDisabled || undefined" :class="menuItemClasses">
      <component :is="icon" v-if="icon" :class="menuIconClasses" aria-hidden="true" />
      <span class="min-w-0 flex-1 truncate"><slot /></span>
      <!-- The mark is an icon, not only a color; reka-ui also sets aria-checked -->
      <DropdownMenuItemIndicator as-child>
        <Check class="size-4 shrink-0 text-primary" aria-hidden="true" />
      </DropdownMenuItemIndicator>
    </div>
  </DropdownMenuRadioItem>
</template>
