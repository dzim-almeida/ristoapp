<script setup lang="ts">
export type CardSize = 'md' | 'lg'

withDefaults(
  defineProps<{
    /** md: 16 px radius (login); lg: 24 px radius (registration), UI-01 D11. */
    size?: CardSize
    /** Root element, e.g. "form" so the card is the form itself. */
    as?: string
  }>(),
  { size: 'md', as: 'div' },
)

defineSlots<{
  header?(): unknown
  default(): unknown
  footer?(): unknown
}>()

const sizes: Record<CardSize, { card: string; section: string }> = {
  md: { card: 'rounded-2xl', section: 'px-7 py-6' },
  lg: { card: 'rounded-3xl', section: 'px-8 py-7' },
}
</script>

<template>
  <component
    :is="as"
    :class="['border border-border/90 bg-surface shadow-card', sizes[size].card]"
  >
    <div v-if="$slots.header" data-part="header" :class="['border-b border-divider', sizes[size].section]">
      <slot name="header" />
    </div>
    <div :class="sizes[size].section">
      <slot />
    </div>
    <div v-if="$slots.footer" data-part="footer" :class="['border-t border-divider', sizes[size].section]">
      <slot name="footer" />
    </div>
  </component>
</template>
