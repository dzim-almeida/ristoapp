<script setup lang="ts">
import type { Component } from 'vue'

import { BaseIconTile, BrandLogo, type IconTileTone } from '@/shared/components'

const { title, icon, tone = 'brand' } = defineProps<{
  title: string
  icon: Component
  tone?: IconTileTone
}>()

defineSlots<{ default(): unknown }>()
</script>

<template>
  <!-- Full screen, no menu and no link to the login: the device has no user session (decision 34) -->
  <div class="flex min-h-dvh flex-col items-center justify-center bg-background px-4 py-10">
    <main class="flex w-full max-w-md flex-col items-center gap-8">
      <BrandLogo size="lg" />
      <section
        aria-labelledby="device-screen-title"
        class="flex w-full flex-col gap-6 rounded-2xl border border-border/90 bg-surface p-6 shadow-field sm:p-8"
      >
        <div class="flex flex-col items-center gap-3 text-center">
          <BaseIconTile :icon="icon" :tone="tone" />
          <h1 id="device-screen-title" class="text-2xl font-bold tracking-tight text-text">{{ title }}</h1>
        </div>
        <slot />
      </section>
    </main>
  </div>
</template>
