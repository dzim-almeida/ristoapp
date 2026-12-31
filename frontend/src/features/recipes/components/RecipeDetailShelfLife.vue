<script setup lang="ts">
import { Timer } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseBadge, BaseSectionHeader } from '@/shared/components'

import { INVENTORY_ITEM_ROUTE_NAME } from '../constants'
import { formatShelfLife } from '../schemas/conservation-mode.schema'
import type { Recipe } from '../types'

const { lives, itemId = null } = defineProps<{
  lives: Recipe['shelf_lives']
  /** Its item, for who opens the Estoque. */
  itemId?: string | null
}>()
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="recipe-shelf-life-title">
    <BaseSectionHeader
      id="recipe-shelf-life-title"
      title="Validade"
      description="Prazo por modo de conservação, contado da conclusão da produção."
      :icon="Timer"
    />
    <!-- An old preparation: without a mode it cannot be produced, so its absence is said (decision 56) -->
    <p v-if="lives.length === 0" class="text-sm text-text-muted">Nenhum prazo cadastrado.</p>
    <ul v-else class="flex flex-col divide-y divide-divider rounded-xl border border-border">
      <li v-for="(life, index) in lives" :key="life.conservation_mode_id" data-part="shelf-life" class="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-3">
        <span class="text-sm font-medium text-text">{{ life.name }}</span>
        <span class="text-xs text-text-muted">{{ life.temperature_range }}{{ life.is_active ? '' : ' · modo inativo' }}</span>
        <BaseBadge v-if="index === 0" tone="info" size="sm" shape="pill">Padrão</BaseBadge>
        <span class="ml-auto text-sm font-semibold text-text tabular-nums">{{ formatShelfLife(life.shelf_life) }}</span>
      </li>
    </ul>
    <RouterLink
      v-if="itemId"
      data-part="stock-link"
      :to="{ name: INVENTORY_ITEM_ROUTE_NAME, params: { itemId } }"
      class="self-start rounded-sm text-sm font-semibold text-primary hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      Ver insumo no Estoque
    </RouterLink>
  </section>
</template>
