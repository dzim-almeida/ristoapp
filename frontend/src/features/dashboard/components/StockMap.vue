<script setup lang="ts">
// For the eyes only: the list beside it says the same
import { useElementSize } from '@vueuse/core'
import { computed, useTemplateRef } from 'vue'

import { usePhone } from '@/shared/composables/useScreen'

import { type Block, treemap } from '../charts/treemap'
import { CHART_COLORS } from '../constants'
import type { Cmv } from '../types'
import { groupColor, groupName, wholeMoney } from '../utils'

type Stock = NonNullable<Cmv['stock']>

const { groups } = defineProps<{ groups: Stock['groups'] }>()

// The size of the main frame until the map is measured
const SIZE = { width: 590, height: 268 }
const GAP = 4

const phone = usePhone()
const { width, height } = useElementSize(useTemplateRef<HTMLElement>('map'))

// Widths of a digit in each size, with its share of "R$", the dot and the space
const LARGE_CHAR = 13.2
const MEDIUM_CHAR = 8
/** A letter of the name, in the middle size. */
const NAME_CHAR = 7

/**
 * How much text a block takes: name and value, large or medium, only the name, or nothing. Over its amount a name may
 * end in dots; an amount, or a name alone, is whole or it is not there.
 */
function textOf(block: Block, name: string, value: string): 'large' | 'medium' | 'name' | null {
  const fits = (padding: number, char: number, text = value): boolean => block.width - padding >= text.length * char
  if (block.width >= 170 && block.height >= 100 && !phone.value && fits(32, LARGE_CHAR)) return 'large'
  if (block.width >= 88 && block.height >= 44 && fits(24, MEDIUM_CHAR)) return 'medium'
  return block.height >= 32 && fits(24, NAME_CHAR, name) ? 'name' : null
}

const blocks = computed(() =>
  // Geometry only: the money stays in decimal text
  treemap(groups.map((row) => Number(row.value)), width.value || SIZE.width, height.value || SIZE.height, GAP).flatMap((block, index) => {
    if (!block) return []
    const { group, value: amount } = groups[index]!
    const value = wholeMoney(amount)
    const name = groupName(group)
    return [{ ...block, id: group.id, name, value, text: textOf(block, name, value), color: CHART_COLORS[groupColor(group)] }]
  }),
)
</script>

<template>
  <div ref="map" data-part="map" aria-hidden="true" class="relative overflow-hidden">
    <div
      v-for="{ id, x, y, width: w, height: h, name, value, text, color } in blocks"
      :key="id"
      data-part="block"
      :class="['absolute overflow-hidden rounded-[10px]', color.bg, color.on, !text ? '' : text === 'large' ? 'p-4' : h < 60 ? 'px-3 py-1.5' : 'p-3']"
      :style="{ left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${h}px` }"
    >
      <template v-if="text">
        <p :class="['truncate leading-4.5', text === 'large' ? 'text-[15px] font-medium' : 'text-caption font-semibold']">{{ name }}</p>
        <p v-if="text !== 'name'" :class="['truncate font-bold tabular-nums', text === 'large' ? 'text-2xl' : 'text-[15px] leading-5']">{{ value }}</p>
      </template>
    </div>
  </div>
</template>
