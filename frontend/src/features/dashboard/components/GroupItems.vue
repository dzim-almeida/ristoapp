<script setup lang="ts">
import { computed, toRef } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseButton, BaseLink, BaseSkeleton } from '@/shared/components'

import { useGroupItems } from '../composables/useGroupItems'
import { useRouteTarget } from '../composables/useRouteTarget'
import { GROUP_ITEMS_PAGE_SIZE, ROUTES } from '../constants'
import { toPeriodQuery } from '../schemas/period-query.schema'
import type { GroupRef, PeriodChoice } from '../types'
import { COUNTED_TOO_MUCH, flowText, isNegative, percent, wholeMoney } from '../utils'
import { CELLS, ITEM_GRID } from './group-grid'
import { FOOT_TAP, ROW_TAP } from './tap-area'

const props = defineProps<{ group: GroupRef; period: PeriodChoice | null }>()

const { data, isError, isFetching, refetch } = useGroupItems(
  toRef(() => props.period),
  toRef(() => props.group.id),
)
const target = useRouteTarget()
const rows = computed(() =>
  (data.value?.data ?? []).map((row) => ({
    ...row,
    warned: isNegative(row.cmv) && props.group.kind !== 'preparations',
    to: target(ROUTES.item, { params: { itemId: row.item.id } }),
  })),
)
const total = computed(() => data.value?.meta.total_items ?? 0)
const all = computed(() =>
  total.value > GROUP_ITEMS_PAGE_SIZE ? target(ROUTES.allItems, { query: { ...toPeriodQuery(props.period), grupo: props.group.id } }) : null,
)
</script>

<template>
  <div role="rowgroup" :aria-busy="!data && !isError" class="border-t border-divider bg-surface-muted py-2.25">
    <template v-if="data">
      <div v-for="row in rows" :key="row.item.id" role="row" data-part="item" :class="[ITEM_GRID, 'gap-y-0.5 pt-2 pb-2.25']">
        <div role="rowheader" class="truncate text-caption font-medium text-text" :title="row.item.name">
          <RouterLink
            v-if="row.to"
            :to="row.to"
            :class="[ROW_TAP, 'rounded-sm underline-offset-2 hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none']"
          >
            {{ row.item.name }}
          </RouterLink>
          <template v-else>{{ row.item.name }}</template>
        </div>
        <div role="cell" :class="[CELLS.account, 'text-xs leading-4', row.warned ? 'font-semibold text-amber' : 'text-text-muted']">
          {{ row.warned ? COUNTED_TOO_MUCH : flowText(row, group.kind) }}
        </div>
        <div role="cell" :class="[CELLS.cmv, 'text-caption']">{{ wholeMoney(row.cmv) }}</div>
        <div role="cell" :class="[CELLS.percent, 'text-caption text-text-body']">{{ percent(row.cmv_percent) }}</div>
        <span aria-hidden="true" class="absolute right-5 bottom-0 left-5 border-b border-border md:left-11" />
      </div>
      <div v-if="all" role="row" class="px-5 pt-2.5 pb-0.75 leading-4.5 md:pl-11">
        <span role="cell"><BaseLink :to="all" size="sm" :class="FOOT_TAP">Ver os {{ total }} insumos ›</BaseLink></span>
      </div>
    </template>

    <div v-else-if="isError" role="row" class="px-5 md:pl-11">
      <div role="cell" class="flex flex-wrap items-center gap-x-4 gap-y-2 py-1">
        <p role="alert" class="text-caption text-text-body">Não foi possível carregar os insumos.</p>
        <BaseButton variant="secondary" size="sm" :loading="isFetching" @click="refetch()">Tentar novamente</BaseButton>
      </div>
    </div>

    <template v-else>
      <div v-for="row in GROUP_ITEMS_PAGE_SIZE" :key="row" class="px-5 py-2.75 md:pl-11"><BaseSkeleton height="h-3.75" /></div>
    </template>
  </div>
</template>
