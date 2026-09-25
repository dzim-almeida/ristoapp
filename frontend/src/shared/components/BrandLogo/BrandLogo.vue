<script setup lang="ts">
import { computed } from 'vue'

import logoOnDarkUrl from '@/shared/assets/brand/logo-on-dark.svg'
import logoUrl from '@/shared/assets/brand/logo.svg'

export type LogoVariant = 'default' | 'on-dark'
export type LogoSize = 'sm' | 'md' | 'lg'

const props = withDefaults(
  defineProps<{
    /** on-dark: "App" in white, for the dark login panel. */
    variant?: LogoVariant
    size?: LogoSize
  }>(),
  { variant: 'default', size: 'md' },
)

// Artwork is 166×40; explicit width/height avoid layout shift while it loads
const ASPECT_RATIO = 166 / 40
const heights: Record<LogoSize, number> = { sm: 24, md: 32, lg: 40 }

const height = computed(() => heights[props.size])
const width = computed(() => Math.round(height.value * ASPECT_RATIO))
const src = computed(() => (props.variant === 'on-dark' ? logoOnDarkUrl : logoUrl))
</script>

<template>
  <img :src="src" alt="RistoApp" :width="width" :height="height" />
</template>
