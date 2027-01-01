<script setup lang="ts">
import { ClipboardList, Plus } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseButton, BaseEmptyState, BaseLink, BaseSkeleton } from '@/shared/components'

import { useRouteTarget } from '../composables/useRouteTarget'
import { CHART_COLORS, ROUTES } from '../constants'
import type { Cmv } from '../types'
import { groupColor, groupName, percent, shortDate, wholeMoney } from '../utils'
import BlockCard from './BlockCard.vue'
import StockMap from './StockMap.vue'
import { FOOT_TAP } from './tap-area'

const { stock } = defineProps<{
  /** undefined while it loads; null without any complete count. */
  stock: Cmv['stock'] | undefined
}>()

const target = useRouteTarget()
const newCount = target(ROUTES.newCount)
const countLink = computed(() => stock && target(ROUTES.countResult, { params: { executionId: stock.count.id } }))
</script>

<template>
  <!-- By the width of the block, not of the screen: the side menu takes its part of a small computer -->
  <div class="@container">
    <BlockCard v-if="stock === undefined" class="grid grid-cols-1 gap-x-7 gap-y-4 p-5 @4xl:grid-cols-[300px_minmax(0,1fr)]">
      <BaseSkeleton width="w-45" height="h-8.5" />
      <BaseSkeleton shape="block" height="h-57.5 sm:h-65 @4xl:h-67" class="@4xl:col-start-2 @4xl:row-span-2 @4xl:row-start-1" />
      <div class="flex flex-col gap-3.5">
        <BaseSkeleton v-for="row in 5" :key="row" height="h-3.5" />
      </div>
    </BlockCard>

    <BlockCard v-else-if="stock === null" class="px-5">
      <BaseEmptyState
        as="h3"
        :icon="ClipboardList"
        title="Nenhuma contagem completa"
        description="Faça uma contagem completa para começar a acompanhar o CMV."
        class="py-11! sm:py-11!"
      >
        <template v-if="newCount" #actions>
          <RouterLink v-slot="{ navigate }" :to="newCount" custom>
            <BaseButton :leading-icon="Plus" @click="navigate">Nova contagem</BaseButton>
          </RouterLink>
        </template>
      </BaseEmptyState>
    </BlockCard>

    <!-- The map comes under the total, and beside everything when both fit -->
    <BlockCard v-else class="grid grid-cols-1 gap-x-7 p-5 @4xl:grid-cols-[300px_minmax(0,1fr)] @4xl:grid-rows-[auto_auto_1fr]">
      <div class="flex flex-col gap-0.5">
        <p class="text-[32px] leading-10 font-bold text-text tabular-nums">{{ wholeMoney(stock.total) }}</p>
        <p class="text-caption leading-4.5 text-text-muted">Na contagem de {{ shortDate(stock.count.day) }} · {{ stock.count.code }}</p>
      </div>
      <StockMap :groups="stock.groups" class="mt-4 h-57.5 sm:h-65 @4xl:col-start-2 @4xl:row-span-3 @4xl:row-start-1 @4xl:mt-0 @4xl:h-auto @4xl:min-h-67" />
      <ul aria-label="Estoque contado por grupo" class="mt-4 @4xl:col-start-1 @4xl:mt-3.5">
        <li v-for="{ group, value, percent: share } in stock.groups" :key="group.id" class="flex h-6.5 items-center gap-2 text-caption">
          <span aria-hidden="true" :class="['size-2.5 shrink-0 rounded-[3px]', CHART_COLORS[groupColor(group)].bg]" />
          <span :title="groupName(group)" class="min-w-0 flex-1 truncate text-text-body">{{ groupName(group) }}</span>
          <span class="shrink-0 font-semibold text-text tabular-nums">{{ wholeMoney(value) }}</span>
          <span class="w-11 shrink-0 text-right text-text-muted tabular-nums">{{ percent(share) }}</span>
        </li>
      </ul>
      <p v-if="countLink" class="flex items-end pt-4 leading-4.5 @4xl:col-start-1 @4xl:pt-5">
        <BaseLink :to="countLink" size="sm" :class="FOOT_TAP">Ver contagem {{ stock.count.code }} ›</BaseLink>
      </p>
    </BlockCard>
  </div>
</template>
