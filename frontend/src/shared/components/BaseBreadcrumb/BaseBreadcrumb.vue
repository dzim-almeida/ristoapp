<script setup lang="ts">
import { ChevronRight } from '@lucide/vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

export interface BreadcrumbItem {
  label: string
  /** Absent on the current page (the last item). */
  to?: RouteLocationRaw
}

withDefaults(
  defineProps<{
    /** From the most general to the current page. */
    items: BreadcrumbItem[]
    /** Below 640 px, shows only the current page, as the page title. */
    compact?: boolean
  }>(),
  { compact: false },
)
</script>

<template>
  <nav aria-label="Caminho de navegação" class="min-w-0">
    <ol class="flex min-w-0 items-center gap-2">
      <li
        v-for="(item, index) in items"
        :key="index"
        :class="[
          'flex min-w-0 items-center gap-2',
          index < items.length - 1 && 'shrink-0',
          compact && index < items.length - 1 && 'max-sm:hidden',
        ]"
      >
        <template v-if="index < items.length - 1">
          <!-- Not a BaseLink: none of its variants has this look (§10.3) -->
          <RouterLink
            v-if="item.to !== undefined"
            :to="item.to"
            class="rounded-sm text-sm font-medium text-text-muted transition-colors hover:text-text hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >
            {{ item.label }}
          </RouterLink>
          <span v-else class="text-sm font-medium text-text-muted">{{ item.label }}</span>
          <ChevronRight class="size-4 shrink-0 text-placeholder" aria-hidden="true" />
        </template>
        <span v-else aria-current="page" :title="item.label" class="truncate text-sm font-semibold text-text">
          {{ item.label }}
        </span>
      </li>
    </ol>
  </nav>
</template>
