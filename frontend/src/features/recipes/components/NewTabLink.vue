<script setup lang="ts">
import { ExternalLink } from '@lucide/vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

/** A page of the system in another tab, so the person doesn't lose this one (the import, Tech-spec 29). */
const { to } = defineProps<{ to: RouteLocationRaw }>()
</script>

<template>
  <RouterLink
    :to="to"
    target="_blank"
    rel="noopener"
    class="inline-flex items-center gap-1.5 rounded-sm text-xs font-semibold text-primary underline underline-offset-2 hover:text-primary-hover focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
  >
    <span><slot /></span>
    <ExternalLink class="size-3 shrink-0" aria-hidden="true" />
    <span class="sr-only">(abre em nova aba)</span>
  </RouterLink>
</template>
