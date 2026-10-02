<script setup lang="ts">
import { ArrowLeft, Construction } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import { BaseButton, BaseEmptyState } from '@/shared/components'

import { HOME_ROUTE_NAME } from './navigation'

// Reads the title and the icon from the route meta, the same source as the sidebar
// and the breadcrumb (NAV-01 R4): no props
const route = useRoute()

const isHome = computed(() => route.name === HOME_ROUTE_NAME)

const title = computed(() => {
  if (route.meta.title) return `${route.meta.title} em desenvolvimento`
  if (import.meta.env.DEV) console.warn(`[navigation] route "${route.fullPath}" has no meta.title`)
  return 'Módulo em desenvolvimento'
})
</script>

<template>
  <BaseEmptyState
    as="h1"
    :icon="route.meta.nav?.icon ?? Construction"
    :title="title"
    description="Este módulo ainda está sendo construído. Quando estiver pronto, ele aparecerá aqui automaticamente."
  >
    <template v-if="!isHome" #actions>
      <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
      <RouterLink v-slot="{ navigate }" :to="{ name: HOME_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" :leading-icon="ArrowLeft" @click="navigate">Voltar ao Painel</BaseButton>
      </RouterLink>
    </template>
  </BaseEmptyState>
</template>
