<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import { LOTS_ROUTE_NAME, PRODUCTION_OVERVIEW_ROUTE_NAME } from '../route'

const { separationRoute = null } = defineProps<{
  /** Route name of "Separação"; null while it does not exist (D1: the tab shows disabled). */
  separationRoute?: string | null
}>()

const route = useRoute()

const tabs = computed(() => [
  { label: 'Visão Geral', name: PRODUCTION_OVERVIEW_ROUTE_NAME },
  { label: 'Lotes e Validade', name: LOTS_ROUTE_NAME },
  { label: 'Separação', name: separationRoute },
])
</script>

<template>
  <!-- Decision 82: the pages of Produções share these tabs; the current one by the route -->
  <nav aria-label="Seções de Produções" class="max-w-full overflow-x-auto">
    <ul class="inline-flex gap-1 rounded-xl bg-surface-subtle p-1">
      <li v-for="tab in tabs" :key="tab.label">
        <RouterLink
          v-if="tab.name"
          :to="{ name: tab.name }"
          :aria-current="route.name === tab.name ? 'page' : undefined"
          :class="[
            'block rounded-lg px-4 py-1.5 text-sm font-medium whitespace-nowrap transition-colors focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none',
            route.name === tab.name ? 'bg-surface text-text shadow-field' : 'text-text-body hover:text-text',
          ]"
        >
          {{ tab.label }}
        </RouterLink>
        <span v-else aria-disabled="true" class="block cursor-not-allowed px-4 py-1.5 text-sm font-medium whitespace-nowrap text-placeholder">
          {{ tab.label }}
        </span>
      </li>
    </ul>
  </nav>
</template>
