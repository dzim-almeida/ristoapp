<script setup lang="ts">
// The unit and the packages in one tap (Stock-Count 70 §6.1): a row that slides sideways when they do not fit (Revisão 3).
import { useResizeObserver } from '@vueuse/core'
import { computed, onMounted, ref, useTemplateRef, watch } from 'vue'

import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS, UNITS_BY_BASE } from '../constants'
import type { MeasurementRowValues } from '../schemas/measurement-form.schema'
import type { ExecutionItem } from '../types'

type Choice = Pick<MeasurementRowValues, 'unit' | 'packageId'>

const { item, choice, packageName = null, disabled = false } = defineProps<{
  item: ExecutionItem['item']
  choice: Choice
  /** The name of the chosen package when it is not active any more. */
  packageName?: string | null
  disabled?: boolean
}>()

const emit = defineEmits<{ choose: [choice: Choice] }>()

const options = computed(() => {
  const list: (Choice & { key: string; label: string; detail: string | null })[] = [
    // The unit the item is shown in comes first
    ...[...UNITS_BY_BASE[item.base_unit]]
      .sort((a, b) => Number(b === item.unit) - Number(a === item.unit))
      .map((unit) => ({ key: unit, label: UNIT_LABELS[unit], detail: null, unit, packageId: null })),
    ...item.packages.map((pack) => ({
      key: pack.id,
      label: pack.name,
      detail: `${formatDecimal(pack.factor)} ${UNIT_LABELS[item.base_unit]}`,
      unit: null,
      packageId: pack.id,
    })),
  ]
  if (choice.packageId && !list.some((option) => option.packageId === choice.packageId)) {
    list.push({ key: choice.packageId, label: packageName ?? 'Fardo', detail: null, unit: null, packageId: choice.packageId })
  }
  return list
})
const isChosen = (option: Choice) => option.packageId === choice.packageId && option.unit === choice.unit

const row = useTemplateRef<HTMLElement>('row')
/** Which side still has options out of sight: that edge fades, so the row reads as one that slides. */
const more = ref({ left: false, right: false })
function measure(): void {
  const el = row.value
  if (!el) return
  more.value = { left: el.scrollLeft > 1, right: el.scrollLeft + el.clientWidth < el.scrollWidth - 1 }
}
/** The chosen option goes to the middle: the ones beside it stay within reach. */
function showChosen(): void {
  const el = row.value
  const chosen = el?.querySelector<HTMLElement>('[aria-pressed="true"]')
  if (el && chosen) el.scrollLeft = chosen.offsetLeft - (el.clientWidth - chosen.offsetWidth) / 2
  measure()
}
onMounted(showChosen)
useResizeObserver(row, showChosen)
watch(() => [item.id, choice.unit, choice.packageId], showChosen, { flush: 'post' })

const fade = computed(() => {
  const { left, right } = more.value
  if (!left && !right) return undefined
  return `linear-gradient(to right, ${left ? 'transparent, #000 2rem' : '#000 0'}, ${right ? '#000 calc(100% - 2rem), transparent' : '#000 100%'})`
})

const chip =
  'flex min-h-11 min-w-20 max-w-44 shrink-0 grow touch-manipulation flex-col items-center justify-center rounded-xl border px-3 text-sm leading-tight font-semibold focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:opacity-50'
const tone = (option: Choice) => (isChosen(option) ? 'border-primary bg-primary-soft text-primary' : 'border-border bg-surface text-text-body')
</script>

<template>
  <!-- The room around the row keeps the focus ring from being cut -->
  <div
    ref="row"
    data-part="units"
    role="group"
    aria-label="Unidade ou fardo"
    class="relative -m-1 flex gap-2 overflow-x-auto overscroll-x-contain p-1 [scrollbar-width:none] motion-safe:scroll-smooth"
    :style="{ maskImage: fade }"
    @scroll.passive="measure"
  >
    <button
      v-for="option in options"
      :key="option.key"
      type="button"
      :class="[chip, tone(option)]"
      :aria-pressed="isChosen(option)"
      :disabled="disabled"
      @click="emit('choose', { unit: option.unit, packageId: option.packageId })"
    >
      <span class="max-w-full truncate">{{ option.label }}</span>
      <span v-if="option.detail" class="max-w-full truncate text-xs font-normal">{{ option.detail }}</span>
    </button>
  </div>
</template>
