<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'

// The pages of Configurações come from other features: the tabs come from the route (Operational 06)
const route = useRoute()
const tabs = computed(() => route.matched.find((record) => record.meta.settingsTabs)?.meta.settingsTabs ?? [])
const isActive = (path: string) => route.matched.some((record) => record.path === path)
</script>

<template>
  <div class="flex flex-col gap-6">
    <nav v-if="tabs.length > 1" aria-label="Páginas de configurações" class="-mx-4 overflow-x-auto px-4 sm:mx-0 sm:px-0">
      <ul class="flex min-w-max gap-1 border-b border-border">
        <li v-for="tab in tabs" :key="tab.name">
          <RouterLink
            :to="{ name: tab.name }"
            :aria-current="isActive(tab.path) ? 'page' : undefined"
            class="-mb-px flex h-11 items-center border-b-2 px-3 text-sm font-semibold whitespace-nowrap transition-colors focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            :class="isActive(tab.path) ? 'border-primary text-text' : 'border-transparent text-text-muted hover:text-text-body'"
          >
            {{ tab.label }}
          </RouterLink>
        </li>
      </ul>
    </nav>
    <RouterView />
  </div>
</template>
