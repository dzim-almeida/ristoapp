<script setup lang="ts">
import { BookOpen, ExternalLink } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { RECIPE_ROUTE_NAME } from '../constants'
import type { Order } from '../types'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const { order } = defineProps<{ order: Order }>()
</script>

<template>
  <!-- "Ficha técnica" of the Figma (480:868); every role reads the recipe -->
  <section data-part="recipe-card" aria-label="Ficha técnica" class="flex gap-4 rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <span class="flex size-12 shrink-0 items-center justify-center rounded-xl bg-primary-soft text-primary">
      <BookOpen class="size-5" aria-hidden="true" />
    </span>
    <div class="min-w-0 flex-1">
      <p class="text-xs font-semibold tracking-wider text-text-muted uppercase">Ficha técnica</p>
      <p class="mt-1 font-semibold text-text">{{ order.recipe.code }} · {{ order.recipe.name }}</p>
      <RouterLink
        data-part="recipe-link"
        :to="{ name: routeName(RECIPE_ROUTE_NAME), params: { recipeId: order.recipe.id } }"
        class="mt-1 inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
      >
        Abrir ficha técnica
        <ExternalLink class="size-3.5" aria-hidden="true" />
      </RouterLink>
    </div>
  </section>
</template>
