<script setup lang="ts">
import { computed } from 'vue'

import logoMarkUrl from '@/shared/assets/brand/logo-mark.svg'
import logoOnDarkUrl from '@/shared/assets/brand/logo-on-dark.svg'
import logoUrl from '@/shared/assets/brand/logo.svg'

export type LogoVariant = 'default' | 'on-dark' | 'mark'
export type LogoSize = 'sm' | 'md' | 'lg'

const props = withDefaults(
  defineProps<{
    /** on-dark: "App" in white, for the dark login panel. mark: the symbol only, square. */
    variant?: LogoVariant
    size?: LogoSize
  }>(),
  { variant: 'default', size: 'md' },
)

// Artwork is 166×40 (the mark is 32×32); explicit width/height avoid layout shift while it loads
const ASPECT_RATIO = 166 / 40
const heights: Record<LogoSize, number> = { sm: 24, md: 32, lg: 40 }
const sources: Record<LogoVariant, string> = {
  default: logoUrl,
  'on-dark': logoOnDarkUrl,
  mark: logoMarkUrl,
}

const height = computed(() => heights[props.size])
const width = computed(() =>
  props.variant === 'mark' ? height.value : Math.round(height.value * ASPECT_RATIO),
)
const src = computed(() => sources[props.variant])
</script>

<template>
  <img :src="src" alt="RistoApp" :width="width" :height="height" />
</template>
