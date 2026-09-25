<script setup lang="ts">
import { Star } from '@lucide/vue'
import { h, type FunctionalComponent } from 'vue'

import panelPhoto from '@/shared/assets/login-panel.webp'
import { BaseBadge, BrandLogo } from '@/shared/components'

import { LOGIN_PANEL_BADGE, LOGIN_PANEL_QUOTE, LOGIN_PANEL_TEXT } from '../constants'
import type { BrandStat } from '../types'

withDefaults(
  defineProps<{
    /** Only confirmed numbers; the block is hidden when empty (Spec 10 §7). */
    stats?: BrandStat[]
  }>(),
  { stats: () => [] },
)

/** Same breakpoint as AuthSplitLayout (lg). */
const PANEL_MIN_WIDTH_PX = 1024
const TRANSPARENT_PIXEL = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'

// The Figma star is solid; Lucide icons are outlines
const FilledStar: FunctionalComponent = (_, { attrs }) => h(Star, { ...attrs, fill: 'currentColor' })
</script>

<template>
  <div class="relative isolate flex h-full min-h-dvh flex-col overflow-hidden bg-slate-950 p-16 text-white">
    <!-- Decorative background, as in the Figma: photo in luminosity at 40%, gradient
         and two blurred circles. The panel only shows from 1024 px; below that the
         <picture> resolves to the inline 1×1 fallback and the photo is never fetched
         (loading="lazy" inside display:none still downloads it in Chrome). -->
    <picture>
      <source :media="`(min-width: ${PANEL_MIN_WIDTH_PX}px)`" :srcset="panelPhoto" type="image/webp" />
      <img
        data-part="photo"
        :src="TRANSPARENT_PIXEL"
        alt=""
        decoding="async"
        class="absolute inset-0 -z-10 size-full scale-105 object-cover opacity-40 mix-blend-luminosity"
      />
    </picture>
    <div
      class="absolute inset-0 -z-10 bg-linear-to-t from-slate-950 via-slate-950/75 to-slate-900/80"
      aria-hidden="true"
    />
    <div class="absolute -top-24 -left-24 -z-10 size-96 rounded-full bg-primary/20 blur-[32px]" aria-hidden="true" />
    <div class="absolute right-0 bottom-12 -z-10 size-80 rounded-full bg-primary-active/15 blur-[32px]" aria-hidden="true" />

    <BrandLogo variant="on-dark" size="lg" class="self-start" />

    <div class="flex flex-1 flex-col justify-center gap-6">
      <BaseBadge tone="inverse" size="md" uppercase :icon="FilledStar" class="self-start">
        {{ LOGIN_PANEL_BADGE }}
      </BaseBadge>
      <blockquote class="max-w-lg font-display text-[32px] leading-tight">
        {{ LOGIN_PANEL_QUOTE }}
      </blockquote>
      <p class="max-w-lg text-sm leading-relaxed text-slate-400">{{ LOGIN_PANEL_TEXT }}</p>

      <dl v-if="stats.length" class="mt-4 grid grid-cols-2 gap-8 border-t border-white/10 pt-8">
        <!-- dt/dd order is semantic; flex-col-reverse shows the value above its label -->
        <div v-for="stat in stats" :key="stat.label" class="flex flex-col-reverse gap-1">
          <dt class="text-xs text-slate-400">{{ stat.label }}</dt>
          <dd class="font-heading text-3xl font-bold">{{ stat.value }}</dd>
        </div>
      </dl>
    </div>
  </div>
</template>
