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

const { stock } = defineProps<{
  /** undefined while it loads; null without any complete count. */
  stock: Cmv['stock'] | undefined
}>()

const target = useRouteTarget()
const newCount = target(ROUTES.newCount)
const countLink = computed(() => stock && target(ROUTES.countResult, { params: { executionId: stock.count.id } }))
</script>

<template>
  <BlockCard v-if="stock === undefined" class="grid grid-cols-1 gap-x-7 gap-y-5 p-5 md:grid-cols-[300px_minmax(0,1fr)]">
    <div class="flex flex-col gap-3.5">
      <BaseSkeleton width="w-45" height="h-8.5" />
      <BaseSkeleton v-for="row in 5" :key="row" height="h-3.5" />
    </div>
    <BaseSkeleton shape="block" height="h-52 md:h-67" class="max-md:order-first" />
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

  <!-- The map comes after the total on a phone, and beside everything from 768 px on -->
  <BlockCard v-else class="grid grid-cols-1 gap-x-7 p-5 md:grid-cols-[300px_minmax(0,1fr)] md:grid-rows-[auto_auto_1fr]">
    <div class="flex flex-col gap-0.5">
      <p class="text-[32px] leading-10 font-bold text-text tabular-nums">{{ wholeMoney(stock.total) }}</p>
      <p class="text-caption leading-4.5 text-text-muted">Na contagem de {{ shortDate(stock.count.day) }} · {{ stock.count.code }}</p>
    </div>
    <StockMap :groups="stock.groups" class="mt-3.5 h-52 md:col-start-2 md:row-span-3 md:row-start-1 md:mt-0 md:h-auto md:min-h-67" />
    <ul aria-label="Estoque contado por grupo" class="mt-3.5 md:col-start-1">
      <li v-for="{ group, value, percent: share } in stock.groups" :key="group.id" class="flex h-6.5 items-center gap-2 text-caption">
        <span aria-hidden="true" :class="['size-2.5 shrink-0 rounded-[3px]', CHART_COLORS[groupColor(group)].bg]" />
        <span :title="groupName(group)" class="min-w-0 flex-1 truncate text-text-body">{{ groupName(group) }}</span>
        <span class="shrink-0 font-semibold text-text tabular-nums">{{ wholeMoney(value) }}</span>
        <span class="w-11 shrink-0 text-right text-text-muted tabular-nums">{{ percent(share) }}</span>
      </li>
    </ul>
    <p v-if="countLink" class="flex items-end pt-5 leading-4.5 md:col-start-1">
      <BaseLink :to="countLink" size="sm">Ver contagem {{ stock.count.code }} ›</BaseLink>
    </p>
  </BlockCard>
</template>
