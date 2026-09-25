<script setup lang="ts">
import { BaseLink, BrandLogo } from '@/shared/components'

defineSlots<{
  /** Right side of the top bar (e.g. the link to the login). */
  'header-actions'?(): unknown
  default(): unknown
}>()
</script>

<template>
  <div class="public-layout flex min-h-dvh flex-col bg-background">
    <header class="border-b border-border bg-surface">
      <div class="mx-auto flex h-19.5 max-w-6xl items-center justify-between gap-4 px-4 sm:px-8">
        <!-- The logo leads to the login screen -->
        <BaseLink :to="{ name: 'login' }" aria-label="RistoApp, ir para o login">
          <BrandLogo size="lg" />
        </BaseLink>
        <slot name="header-actions" />
      </div>
    </header>

    <main class="mx-auto w-full max-w-[672px] flex-1 px-4 pt-8 pb-16 sm:px-0">
      <slot />
    </main>
  </div>
</template>

<style scoped>
/* The two radial glows of the Figma (1280 px frame): slate at the bottom right,
   rose at the top left, both fading out halfway through the radius. */
.public-layout {
  background-image:
    radial-gradient(1810px 1656px at 100% 100%, color-mix(in srgb, var(--rs-divider) 80%, transparent), transparent 50%),
    radial-gradient(1810px 1656px at 0 0, color-mix(in srgb, var(--rs-glow) 3%, transparent), transparent 50%);
}
</style>
