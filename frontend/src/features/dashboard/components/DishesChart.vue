<script setup lang="ts">
import { onClickOutside, useElementSize } from '@vueuse/core'
import { computed, ref, useTemplateRef, watch } from 'vue'
import { useRouter } from 'vue-router'

import { usePhone } from '@/shared/composables/useScreen'
import { useTouchInput } from '@/shared/composables/useTouchInput'
import { formatDecimal } from '@/shared/utils/decimal'

import { type Bubble, nearestBubble, plotDishes, samePoint, walkOrder } from '../charts/dishes-plot'
import { useRouteTarget } from '../composables/useRouteTarget'
import { HEALTH_COLORS } from '../constants'
import type { DishRow } from '../types'
import { dishCost, dishRoute, dishSold } from '../utils'
import DishTip from './DishTip.vue'
import SizeLegend from './SizeLegend.vue'

const props = defineProps<{ dishes: DishRow[]; sized: boolean }>()

const BANDS = {
  profitable: { name: 'Lucrativo', short: 'Lucrativo', range: 'abaixo de 28%', area: 'fill-success-soft', box: 'fill-success-soft stroke-success-border', text: 'fill-success-text' },
  balanced: { name: 'Equilibrado', short: 'Equil.', range: '28% a 35%', area: 'fill-divider', box: 'fill-divider stroke-border-strong', text: 'fill-text-body' },
  alert: { name: 'Alerta', short: 'Alerta', range: 'acima de 35%', area: 'fill-danger-soft', box: 'fill-danger-soft stroke-danger-border', text: 'fill-danger-text' },
} as const
const BAND_HEIGHT = 24
/** The name and its range fit from here on. */
const WIDE_BAND = 145
/** The width of the main frame until the chart is measured. */
const WIDTH = { phone: 316, regular: 918 }
const TIP_GAP = 14
const TIP_WIDTH = { one: 216, list: 264 }

const phone = usePhone()
const touch = useTouchInput()
/** The finger would cover a tip: the dish goes under the chart. */
const below = computed(() => phone.value || touch.value)

const root = useTemplateRef<HTMLElement>('root')
const box = useTemplateRef<HTMLElement>('box')
const { width: measured } = useElementSize(box)
const { height: tipHeight } = useElementSize(useTemplateRef<HTMLElement>('tip'), undefined, { box: 'border-box' })
const width = computed(() => measured.value || (phone.value ? WIDTH.phone : WIDTH.regular))
const height = computed(() => (phone.value ? 280 : 322))

const plot = computed(() => plotDishes(props.dishes, { width: width.value, height: height.value, phone: phone.value }))
const order = computed(() => walkOrder(plot.value.bubbles))
const bands = computed(() =>
  plot.value.bands.map((band) => {
    const text = BANDS[band.health]
    const name = phone.value ? text.short : text.name
    return { ...band, text, name: band.label.width >= WIDE_BAND ? `${name} · ${text.range}` : name, padding: band.label.width >= 100 ? 8 : 4 }
  }),
)
const costs = computed(() =>
  plot.value.costs.map(({ value, y, cents }) => {
    const amount = formatDecimal(String(value), cents ? { minPlaces: 2, maxPlaces: 2 } : {})
    return { y, text: phone.value ? amount : `R$ ${amount}` }
  }),
)

// --- The chosen dish ---------------------------------------------------------------------------------

/** `hover` follows the pointer; `fixed` stays after a click or a touch; `keys` is one dish at a time. */
interface Choice {
  key: string
  by: 'hover' | 'fixed' | 'keys'
}
const choice = ref<Choice | null>(null)
const chosen = computed(() => {
  const bubble = plot.value.bubbles.find(({ key }) => key === choice.value?.key)
  if (!bubble) return []
  return choice.value?.by === 'keys' ? [bubble] : samePoint(plot.value.bubbles, bubble)
})
const fixed = computed(() => choice.value?.by === 'fixed')
watch(
  () => props.dishes,
  () => (choice.value = null),
)

const router = useRouter()
const target = useRouteTarget()
function open({ dish }: Bubble): void {
  const to = target(...dishRoute(dish))
  if (to) void router.push(to)
}

function bubbleAt(event: MouseEvent): Bubble | null {
  const area = box.value!.getBoundingClientRect()
  return nearestBubble(plot.value.bubbles, { x: event.clientX - area.left, y: event.clientY - area.top })
}
function onMove(event: MouseEvent): void {
  if (below.value || fixed.value) return
  const bubble = bubbleAt(event)
  choice.value = bubble && { key: bubble.key, by: 'hover' }
}
function onClick(event: MouseEvent): void {
  const bubble = bubbleAt(event)
  if (!bubble) choice.value = null
  else if (below.value || samePoint(plot.value.bubbles, bubble).length > 1) choice.value = { key: bubble.key, by: 'fixed' }
  else open(bubble)
}
/** Drops the choice made that way; another one stays. */
function drop(by: Choice['by']): void {
  if (choice.value?.by === by) choice.value = null
}
onClickOutside(root, () => drop('fixed'))

function walk(step: 1 | -1): void {
  const count = order.value.length
  if (!count) return
  const current = order.value.findIndex(({ key }) => key === choice.value?.key)
  const next = current < 0 ? (step > 0 ? 0 : count - 1) : Math.min(Math.max(current + step, 0), count - 1)
  choice.value = { key: order.value[next]!.key, by: 'keys' }
}
function openChosen(): void {
  if (chosen.value.length === 1) open(chosen.value[0]!)
}
const spoken = computed(() => {
  if (choice.value?.by !== 'keys' || !chosen.value[0]) return ''
  const { dish } = chosen.value[0]
  return [dish.name, dishCost(dish), dishSold(dish), dish.estimated && 'Custo estimado pela ficha de hoje'].filter(Boolean).join('. ')
})

// --- The tip, beside the bubble ----------------------------------------------------------------------

const clamp = (value: number, most: number): number => Math.max(0, Math.min(value, most))
const tip = computed(() => {
  if (below.value || !chosen.value.length) return null
  const wide = chosen.value.length > 1 ? TIP_WIDTH.list : TIP_WIDTH.one
  const right = Math.max(...chosen.value.map(({ x, r }) => x + r)) + TIP_GAP
  const left = Math.min(...chosen.value.map(({ x, r }) => x - r)) - TIP_GAP - wide
  const middle = chosen.value.reduce((sum, { y }) => sum + y, 0) / chosen.value.length
  return {
    width: `${wide}px`,
    left: `${clamp(right + wide <= width.value ? right : left, width.value - wide)}px`,
    top: `${clamp(middle - tipHeight.value / 2, height.value - tipHeight.value)}px`,
  }
})
</script>

<template>
  <div ref="root" class="text-xs leading-4 text-text-muted" @keydown.esc="choice = null">
    <p aria-hidden="true" class="pb-1.5">Custo de um prato, em R$</p>
    <div class="relative">
      <div
        ref="box"
        role="application"
        tabindex="0"
        aria-label="Gráfico de pratos. Use as setas para andar pelos pratos."
        :class="['rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none', chosen.length && !fixed && 'cursor-pointer']"
        @pointermove="onMove"
        @pointerleave="drop('hover')"
        @click="onClick"
        @keydown.right.prevent="walk(1)"
        @keydown.left.prevent="walk(-1)"
        @keydown.enter.prevent="openChosen"
        @blur="drop('keys')"
      >
        <svg aria-hidden="true" :height="height + 24" class="block w-full overflow-visible text-2xs">
          <g v-for="{ health, x, end, label, name, padding, text } in bands" :key="health" data-part="band">
            <rect :x="x" :y="BAND_HEIGHT" :width="end - x" :height="plot.base - BAND_HEIGHT" :class="text.area" fill-opacity="0.6" />
            <rect :x="label.x + 0.5" y="0.5" :width="label.width - 1" :height="BAND_HEIGHT - 1" rx="3.5" :class="text.box" />
            <text :x="label.x + padding" y="16" :class="['font-semibold', text.text]">{{ name }}</text>
          </g>
          <g v-for="{ y, text } in costs" :key="y" data-part="cost">
            <line :x1="plot.left" :x2="plot.right" :y1="y" :y2="y" class="stroke-border" />
            <text :x="plot.left - 8" :y="y + 4" text-anchor="end" class="fill-text-muted">{{ text }}</text>
          </g>
          <line v-for="{ health, x } in bands.slice(1)" :key="health" :x1="x" :x2="x" :y1="BAND_HEIGHT" :y2="plot.base" class="stroke-chart-silver" stroke-dasharray="3 4" />
          <line v-if="plot.over" data-part="over" :x1="plot.over.x" :x2="plot.over.x" :y1="plot.top" :y2="plot.base" class="stroke-primary" stroke-opacity="0.6" stroke-dasharray="3 4" />
          <line :x1="plot.left" :x2="plot.right" :y1="plot.base" :y2="plot.base" class="stroke-border-strong" />
          <text v-for="{ value, x } in plot.percents" :key="value" :x="x" :y="plot.base + 18" text-anchor="middle" class="fill-text-muted">{{ value }}%</text>
          <text v-if="plot.over" :x="plot.over.center" :y="plot.base + 18" text-anchor="middle" class="fill-danger-text">+ de 50%</text>

          <circle
            v-for="{ key, dish, x, y, r } in plot.bubbles"
            :key="key"
            data-part="bubble"
            :cx="x"
            :cy="y"
            :r="r"
            :class="['stroke-surface', HEALTH_COLORS[dish.health ?? 'balanced']]"
            fill-opacity="0.92"
            stroke-width="1.5"
          />
          <circle v-for="{ key, x, y, r } in chosen" :key="key" data-part="ring" :cx="x" :cy="y" :r="r + 4" class="fill-none stroke-text" stroke-width="2" />
        </svg>
      </div>
      <div v-if="tip" ref="tip" data-part="tip" :style="tip" :class="['absolute z-10', !fixed && 'pointer-events-none']">
        <DishTip :dishes="chosen.map(({ dish }) => dish)" />
      </div>
    </div>
    <p aria-hidden="true" class="text-right">CMV % do prato</p>
    <SizeLegend v-if="phone && sized" class="pt-2" />
    <DishTip v-if="below && chosen.length" data-part="chosen" :dishes="chosen.map(({ dish }) => dish)" card class="mt-3" />
    <p aria-live="polite" class="sr-only">{{ spoken }}</p>
  </div>
</template>
