<script setup lang="ts">
import { BaseLink } from '@/shared/components'

// Same addresses as "Termos de uso" (Spec 11) and "Fale com o suporte" (Spec 10),
// read from the environment: shared/ must not import the auth constants. Without
// an address the link is hidden, as on those screens (UI-03 revision 3)
const termsUrl = import.meta.env.VITE_TERMS_URL || null
const supportUrl = import.meta.env.VITE_SUPPORT_URL || null

// From the current date, so it never gets old (D4)
const year = new Date().getFullYear()
</script>

<template>
  <footer
    class="flex min-h-12 shrink-0 flex-col items-center justify-center gap-x-5 gap-y-2 border-t border-border bg-surface px-4 py-3 text-center sm:flex-row sm:justify-between sm:px-6 sm:text-left lg:px-8"
  >
    <!-- Written normally and uppercased by CSS: screen readers read words, not letters -->
    <p class="text-2xs font-semibold tracking-widest text-text-muted uppercase">
      RistoApp Management System © {{ year }}
    </p>
    <div v-if="termsUrl || supportUrl" class="flex items-center gap-5">
      <BaseLink v-if="termsUrl" :href="termsUrl" variant="subtle" size="xs">Termos</BaseLink>
      <BaseLink v-if="supportUrl" :href="supportUrl" variant="subtle" size="xs">Ajuda</BaseLink>
    </div>
  </footer>
</template>
