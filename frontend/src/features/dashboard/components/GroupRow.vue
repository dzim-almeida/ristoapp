<script setup lang="ts">
// The whole row opens the group; from the keyboard, its button does
import { ChevronRight } from '@lucide/vue'
import { computed } from 'vue'

import { CHART_COLORS } from '../constants'
import type { Cmv } from '../types'
import { COUNTED_TOO_MUCH, flowText, groupColor, groupName, isNegative, percent, wholeMoney } from '../utils'
import FlowBar from './FlowBar.vue'
import { CELLS, GROUP_GRID } from './group-grid'

const { row } = defineProps<{
  row: NonNullable<Cmv['groups']>['rows'][number]
  largest: number
  open: boolean
  /** Id of the items it opens. */
  controls: string
}>()
defineEmits<{ toggle: [] }>()

const name = computed(() => groupName(row.group))
const color = computed(() => groupColor(row.group))
const preparations = computed(() => row.group.kind === 'preparations')
</script>

<template>
  <div role="row" data-part="line" :class="[GROUP_GRID, 'cursor-pointer gap-y-2 border-t border-divider py-3 hover:bg-surface-muted md:py-2']" @click="$emit('toggle')">
    <div role="rowheader" class="flex min-w-0 items-center gap-2">
      <button
        type="button"
        :aria-label="`Ver insumos de ${name}`"
        :aria-expanded="open"
        :aria-controls="open ? controls : undefined"
        class="shrink-0 cursor-pointer rounded-sm text-text-muted focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none max-md:absolute max-md:top-3.5 max-md:right-5"
        @click.stop="$emit('toggle')"
      >
        <ChevronRight :class="['size-4 transition-transform motion-reduce:transition-none', open && 'rotate-90']" />
      </button>
      <span aria-hidden="true" :class="['size-2.5 shrink-0 rounded-[3px]', CHART_COLORS[color].bg]" />
      <span :title="name" class="truncate text-sm leading-5 font-semibold text-text">{{ name }}</span>
    </div>
    <div role="cell" :class="[CELLS.account, 'flex flex-col gap-1.75 md:gap-1.25']">
      <FlowBar :cmv="row.cmv" :closing="row.closing_value" :largest="largest" :color="color" />
      <div class="text-xs leading-4 text-text-muted">
        <p>{{ flowText(row, row.group.kind) }}</p>
        <p v-if="preparations">No CMV entra só a variação do estoque.</p>
        <p v-else-if="isNegative(row.cmv)" class="font-semibold text-amber">{{ COUNTED_TOO_MUCH }}</p>
      </div>
    </div>
    <div role="cell" :class="CELLS.cmv">{{ wholeMoney(row.cmv) }}</div>
    <div role="cell" :class="[CELLS.percent, 'text-text-body']">{{ percent(row.cmv_percent) }}</div>
  </div>
</template>
