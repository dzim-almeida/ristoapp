<script setup lang="ts">
import { computed, type Component } from 'vue'

import BaseSpinner from '../BaseSpinner/BaseSpinner.vue'

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'dashed'
export type ButtonSize = 'sm' | 'md' | 'lg'

const props = withDefaults(
  defineProps<{
    variant?: ButtonVariant
    size?: ButtonSize
    /** Defaults to "button": the HTML default ("submit") would submit any enclosing form. */
    type?: 'button' | 'submit' | 'reset'
    block?: boolean
    loading?: boolean
    disabled?: boolean
    leadingIcon?: Component
    trailingIcon?: Component
  }>(),
  { variant: 'primary', size: 'md', type: 'button', block: false, loading: false, disabled: false },
)

const emit = defineEmits<{ click: [event: MouseEvent] }>()

const variants: Record<ButtonVariant, string> = {
  primary:
    'bg-primary text-white shadow-primary hover:bg-primary-hover active:bg-primary-active',
  secondary: 'border border-border bg-surface text-text hover:bg-surface-muted',
  ghost: 'text-text-body hover:bg-surface-subtle',
  // Neutral dashed outline, the brand color only on hover ("Adicionar grupo", UI 17 §6.3)
  dashed:
    'border border-dashed border-border-strong bg-transparent text-text-body hover:border-primary hover:bg-primary-soft hover:text-primary',
}

const sizes: Record<ButtonSize, string> = {
  sm: 'h-9 gap-1.5 px-3 text-sm',
  md: 'h-11 gap-2 px-4 text-sm',
  lg: 'h-12 gap-2 px-5 text-sm',
}

// The spinner takes the place of an icon so the width never changes. Without
// icons, it is overlaid on the (invisible) content.
const spinnerSlot = computed<'leading' | 'trailing' | 'overlay' | null>(() => {
  if (!props.loading) return null
  if (props.leadingIcon) return 'leading'
  if (props.trailingIcon) return 'trailing'
  return 'overlay'
})

function onClick(event: MouseEvent): void {
  if (props.loading || props.disabled) {
    // Also blocks the native form submission of a loading submit button
    event.preventDefault()
    return
  }
  emit('click', event)
}
</script>

<template>
  <button
    :type="type"
    :disabled="disabled"
    :aria-busy="loading || undefined"
    :class="[
      'relative inline-flex items-center justify-center rounded-xl font-semibold transition-colors',
      'focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-focus-ring',
      'disabled:cursor-not-allowed disabled:opacity-60 disabled:shadow-none',
      variants[variant],
      sizes[size],
      block && 'w-full',
      loading && 'cursor-wait',
    ]"
    @click="onClick"
  >
    <BaseSpinner v-if="spinnerSlot === 'leading'" size="sm" />
    <component :is="leadingIcon" v-else-if="leadingIcon" class="size-4 shrink-0" aria-hidden="true" />

    <span :class="['inline-flex items-center', spinnerSlot === 'overlay' && 'invisible']">
      <slot />
    </span>

    <BaseSpinner v-if="spinnerSlot === 'trailing'" size="sm" />
    <component :is="trailingIcon" v-else-if="trailingIcon" class="size-4 shrink-0" aria-hidden="true" />

    <span v-if="spinnerSlot === 'overlay'" class="absolute inset-0 flex items-center justify-center">
      <BaseSpinner size="sm" />
    </span>
  </button>
</template>
