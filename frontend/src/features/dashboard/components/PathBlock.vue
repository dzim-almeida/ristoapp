<script setup lang="ts">
import { computed } from 'vue'

import { BaseSkeleton } from '@/shared/components'
import { usePhone } from '@/shared/composables/useScreen'

import { flow } from '../charts/flow'
import type { Cmv } from '../types'
import { pathLines, wholeMoney } from '../utils'
import BlockCard from './BlockCard.vue'
import BlockTotal from './BlockTotal.vue'
import PathFlow from './PathFlow.vue'
import ShareBar from './ShareBar.vue'

const { path, sales = null } = defineProps<{
  /** undefined while it loads. */
  path: NonNullable<Cmv['path']> | undefined
  sales?: Cmv['sales']
}>()

const TITLE = 'CMV do período por caminho'

const phone = usePhone()
const lines = computed(() => (path ? pathLines(path, sales) : []))
// Geometry only: the money stays in decimal text
const drawing = computed(() => flow(lines.value.map((line) => Number(line.amount))))
</script>

<template>
  <BlockCard v-if="!path" :title="TITLE">
    <template #aside><BaseSkeleton width="w-28" height="h-7" /></template>
    <div class="px-5 pb-4"><BaseSkeleton shape="block" height="h-72" /></div>
  </BlockCard>

  <BlockCard v-else :title="TITLE">
    <template #aside><BlockTotal :value="wholeMoney(path.total)" /></template>
    <div class="flex gap-4 px-5 pb-2 max-sm:flex-col max-sm:gap-1.5 sm:pb-4">
      <ShareBar v-if="phone" :parts="lines" class="h-5" />
      <PathFlow v-else :lines="lines" :bands="drawing.bands" :height="drawing.height" />

      <ul :aria-label="TITLE" class="min-w-0 flex-1 max-sm:divide-y max-sm:divide-divider">
        <li
          v-for="(line, index) in lines"
          :key="line.key"
          class="flex items-center gap-2.5 max-sm:py-2.5 sm:gap-6"
          :style="phone ? undefined : { height: `${drawing.rows[index]}px` }"
        >
          <template v-if="phone">
            <span v-if="line.amount === null" data-part="square" aria-hidden="true" class="size-3 shrink-0 rounded-[3px] bg-border" />
            <!-- One part alone fills the bar: a square with the color, or the hatch, of the line -->
            <ShareBar v-else data-part="square" :parts="[{ ...line, amount: '1' }]" class="size-3 shrink-0" />
          </template>
          <div class="min-w-0 flex-1">
            <p :class="['text-sm leading-5 font-semibold sm:text-[15px]', line.amount === null ? 'sm:text-text-muted' : 'text-text']">{{ line.label }}</p>
            <p class="text-xs leading-4 text-text-muted sm:mt-px">{{ line.hint }}</p>
          </div>
          <p :class="['shrink-0 text-sm leading-5 font-bold tabular-nums sm:text-base', line.amount === null ? 'text-text-muted' : 'text-text']">{{ line.text }}</p>
        </li>
      </ul>
    </div>
  </BlockCard>
</template>
