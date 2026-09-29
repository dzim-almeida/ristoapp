<script setup lang="ts">
import type { Component } from 'vue'

import BaseTooltip from '../BaseTooltip/BaseTooltip.vue'

export type IconButtonShape = 'rounded' | 'circle'
export type IconButtonHoverTone = 'neutral' | 'brand'

// The root is the tooltip (no element of its own): attributes, classes and the
// listeners of a menu trigger (UI-02 as-child) go to the <button>
defineOptions({ inheritAttrs: false })

const props = withDefaults(
  defineProps<{
    /** Accessible name and tooltip text (required: the button has no visible text). */
    label: string
    /** 20 px icon. Optional when the default slot is used (e.g. an avatar). */
    icon?: Component
    shape?: IconButtonShape
    /** Focusable and not actionable (see below). */
    disabled?: boolean
    /** Shows the label in a tooltip on hover and keyboard focus. */
    tooltip?: boolean
    /** Icon color on hover: neutral (text) or brand red, e.g. the drawer's close button. */
    hoverTone?: IconButtonHoverTone
  }>(),
  { shape: 'rounded', disabled: false, tooltip: true, hoverTone: 'neutral' },
)

const emit = defineEmits<{ click: [event: MouseEvent] }>()

const hoverTones: Record<IconButtonHoverTone, string> = {
  neutral: 'hover:text-text',
  brand: 'hover:text-brand',
}

// aria-disabled instead of the native attribute: an icon-only button has no visible
// text to explain why it does nothing, so it stays focusable, keeps its tooltip
// ("Notificações (em breve)") and screen readers announce name and state (§10.2)
function onClick(event: MouseEvent): void {
  if (props.disabled) {
    event.preventDefault()
    return
  }
  emit('click', event)
}
</script>

<template>
  <BaseTooltip :text="label" :disabled="!tooltip" decorative>
    <button
      type="button"
      v-bind="$attrs"
      :aria-label="label"
      :aria-disabled="disabled || undefined"
      :class="[
        'inline-flex size-11 shrink-0 items-center justify-center text-text-muted transition-colors',
        'hover:bg-surface-subtle motion-reduce:transition-none',
        hoverTones[hoverTone],
        'focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none',
        'aria-disabled:cursor-not-allowed aria-disabled:opacity-60 aria-disabled:hover:bg-transparent aria-disabled:hover:text-text-muted',
        shape === 'circle' ? 'rounded-full' : 'rounded-xl',
      ]"
      @click="onClick"
    >
      <slot>
        <component :is="icon" v-if="icon" class="size-5" aria-hidden="true" />
      </slot>
    </button>
  </BaseTooltip>
</template>
