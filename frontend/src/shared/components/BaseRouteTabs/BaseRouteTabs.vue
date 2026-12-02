<script setup lang="ts">
import { RouterLink, type RouteLocationRaw } from 'vue-router'

defineProps<{
  tabs: RouteTab[]
  /** aria-label of the nav. */
  label: string
}>()
</script>

<script lang="ts">
/** A tab bound to a route; with one tab or none the bar is not rendered (decision 3).
 * The caller decides which one is active (e.g. a page below it). */
export interface RouteTab {
  label: string
  to: RouteLocationRaw
  active: boolean
}
</script>

<template>
  <nav v-if="tabs.length > 1" :aria-label="label" class="-mx-4 overflow-x-auto px-4 sm:mx-0 sm:px-0">
    <ul class="flex min-w-max gap-1 border-b border-border">
      <li v-for="tab in tabs" :key="tab.label">
        <!-- custom: aria-current follows `active`, not the router's exact match -->
        <RouterLink v-slot="{ href, navigate }" :to="tab.to" custom>
          <a
            :href="href"
            :aria-current="tab.active ? 'page' : undefined"
            class="-mb-px flex h-11 items-center border-b-2 px-3 text-sm font-semibold whitespace-nowrap transition-colors outline-none focus-visible:ring-4 focus-visible:ring-focus-ring motion-reduce:transition-none"
            :class="tab.active ? 'border-primary text-text' : 'border-transparent text-text-muted hover:text-text-body'"
            @click="navigate"
          >
            {{ tab.label }}
          </a>
        </RouterLink>
      </li>
    </ul>
  </nav>
</template>
