<script setup lang="ts">
import { DropdownMenuItem } from 'reka-ui'
import { computed, type Component } from 'vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import { menuIconClasses, menuItemClasses } from './menu-styles'

// At most one of `to` (internal route) and `href` (address): passing both is a type error
export type DropdownMenuItemTo =
  | { to?: RouteLocationRaw; href?: never }
  | { href?: string; to?: never }

export type BaseDropdownMenuItemProps = DropdownMenuItemTo & {
  icon?: Component
  /** Focusable and not actionable (D2). */
  disabled?: boolean
  /** Text for the type-ahead search, when the content is not only text. */
  textValue?: string
}

// Destructured defaults (not withDefaults), which would collapse the to/href union (UI-01 revision 4)
const { to, href, icon, disabled = false, textValue } = defineProps<BaseDropdownMenuItemProps>()

const emit = defineEmits<{ select: [event: Event] }>()

const isExternal = computed(() => {
  if (!href) return false
  try {
    return new URL(href, window.location.href).origin !== window.location.origin
  } catch {
    return false
  }
})

// A disabled item never navigates, so it is never a link
const tag = computed(() => {
  if (disabled) return 'div'
  if (to !== undefined) return RouterLink
  return href !== undefined ? 'a' : 'div'
})

const linkAttrs = computed(() => {
  if (tag.value === RouterLink) return { to }
  if (tag.value !== 'a') return {}
  return isExternal.value ? { href, target: '_blank', rel: 'noopener noreferrer' } : { href }
})

// `disabled` is not passed to reka-ui: it would skip the item in the arrow navigation
// and set data-disabled. Canceling the select keeps the menu open and runs nothing (D2).
function onSelect(event: Event): void {
  if (disabled) {
    event.preventDefault()
    return
  }
  emit('select', event)
}
</script>

<template>
  <DropdownMenuItem as-child :text-value="textValue" @select="onSelect">
    <component
      :is="tag"
      v-bind="linkAttrs"
      :aria-disabled="disabled || undefined"
      :class="menuItemClasses"
    >
      <component :is="icon" v-if="icon" :class="menuIconClasses" aria-hidden="true" />
      <span class="min-w-0 flex-1 truncate"><slot /></span>
      <span v-if="isExternal && !disabled" class="sr-only">(abre em nova aba)</span>
      <slot name="trailing" />
    </component>
  </DropdownMenuItem>
</template>
