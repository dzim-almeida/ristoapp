<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import { LOTS_ROUTE_NAME, PRODUCTION_OVERVIEW_ROUTE_NAME, SEPARATION_ROUTE_NAME } from '../route'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const route = useRoute()

const tabs = computed(() => [
  { label: 'Visão Geral', name: routeName(PRODUCTION_OVERVIEW_ROUTE_NAME) },
  { label: 'Lotes e Validade', name: routeName(LOTS_ROUTE_NAME) },
  { label: 'Separação', name: routeName(SEPARATION_ROUTE_NAME) },
])
</script>

<template>
  <!-- Decision 82: the pages of Produções share these tabs; the current one by the route. The
       look of the kind selector of the stock overview (BaseSegmentedControl, tone brand): links
       here, so the classes are repeated (production review R10) -->
  <nav aria-label="Seções de Produções" class="max-w-full overflow-x-auto">
    <ul class="inline-flex gap-1 rounded-xl border border-border bg-surface-muted p-1">
      <li v-for="tab in tabs" :key="tab.label">
        <RouterLink
          v-if="tab.name"
          :to="{ name: tab.name }"
          :aria-current="route.name === tab.name ? 'page' : undefined"
          :class="[
            'flex h-9 items-center rounded-lg border px-5 text-sm font-medium whitespace-nowrap transition-colors focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none motion-reduce:transition-none',
            route.name === tab.name
              ? 'border-primary bg-primary-soft text-primary-hover'
              : 'border-transparent text-text-body hover:text-text',
          ]"
        >
          {{ tab.label }}
        </RouterLink>
        <span v-else aria-disabled="true" class="flex h-9 cursor-not-allowed items-center px-5 text-sm font-medium whitespace-nowrap text-placeholder">
          {{ tab.label }}
        </span>
      </li>
    </ul>
  </nav>
</template>
