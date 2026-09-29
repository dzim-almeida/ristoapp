<script setup lang="ts">
import { User } from '@lucide/vue'
import { computed, type Component } from 'vue'

import { getInitials } from './initials'

export type AvatarSize = 'sm' | 'md'
export type AvatarTone = 'neutral' | 'brand'

const props = withDefaults(
  defineProps<{
    /** Person's name; gives the initials. */
    name?: string
    /** Shown without initials, or always when passed. */
    icon?: Component
    /** sm: 32 px (header); md: 40 px (user card). */
    size?: AvatarSize
    tone?: AvatarTone
    /** 2 px ring: white on neutral, primary-ring on brand. */
    ring?: boolean
  }>(),
  { size: 'md', tone: 'neutral', ring: false },
)

const initials = computed(() => (props.icon ? '' : getInitials(props.name)))

const sizes: Record<AvatarSize, string> = { sm: 'size-8 text-xs', md: 'size-10 text-sm' }

// Initials in bold slate-700, as in the Figma (UI-03 revision 3)
const tones: Record<AvatarTone, { base: string; ring: string }> = {
  neutral: { base: 'bg-surface-strong text-avatar-text', ring: 'ring-2 ring-surface' },
  brand: { base: 'bg-primary text-white', ring: 'ring-2 ring-primary-ring' },
}
</script>

<template>
  <span
    aria-hidden="true"
    :class="[
      'inline-flex shrink-0 items-center justify-center rounded-full font-bold select-none',
      sizes[size],
      tones[tone].base,
      ring && tones[tone].ring,
    ]"
  >
    <!-- Decorative: always next to a written name or inside a named button (§10.1) -->
    <template v-if="initials">{{ initials }}</template>
    <component :is="icon ?? User" v-else class="size-4" />
  </span>
</template>
