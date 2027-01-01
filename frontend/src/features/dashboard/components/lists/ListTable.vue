<script setup lang="ts" generic="Row">
// BaseTable inside the card of the page: the column of the order has its arrow, and each row is a card below 768 px
import { ArrowDown, ArrowUp } from '@lucide/vue'
import { computed } from 'vue'

import { BaseTable, type TableColumn } from '@/shared/components'
import { useCompact } from '@/shared/composables/useScreen'

import type { ListPageState } from '../../composables/useListPage'

const { columns, sort = '' } = defineProps<{
  /** The key of a column that orders the list is the one of the API. */
  columns: TableColumn[]
  rows: Row[]
  rowKey: (row: Row) => string
  caption: string
  state: Pick<ListPageState, 'loading' | 'busy'>
  /** As the API names it: "-cmv". Without it no column has the arrow. */
  sort?: string
  rowExpanded?: (row: Row) => boolean
}>()
const slots = defineSlots<{ [name: string]: ((props: { row: Row }) => unknown) | undefined }>()

const SKELETON_ROWS = 8

const compact = useCompact()
const sorted = computed(() => ({ key: sort.replace('-', ''), down: sort.startsWith('-') }))
</script>

<template>
  <BaseTable
    :columns="columns"
    :rows="rows"
    :row-key="rowKey"
    :caption="caption"
    :loading="state.loading || state.busy"
    :skeleton-rows="SKELETON_ROWS"
    :row-expanded="rowExpanded"
    :stacked="compact"
    class="rounded-none! border-0!"
  >
    <template v-for="{ key, label } in columns" :key="key" #[`header-${key}`]>
      <span v-if="key === sorted.key" class="inline-flex items-center gap-1 text-text">
        {{ label }}<span class="sr-only">{{ sorted.down ? ', ordem decrescente' : ', ordem crescente' }}</span>
        <component :is="sorted.down ? ArrowDown : ArrowUp" aria-hidden="true" class="size-3 stroke-[2.5]" />
      </span>
      <template v-else>{{ label }}</template>
    </template>
    <template v-for="(_, name) in slots" :key="name" #[name]="props"><slot :name="name" v-bind="props as { row: Row }" /></template>
  </BaseTable>
</template>
