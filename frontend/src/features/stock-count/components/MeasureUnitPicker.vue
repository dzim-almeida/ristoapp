<script setup lang="ts">
// The unit and the packages in one tap (Stock-Count 70 §6.1): up to three in sight, the others under "Mais".
import { Check, Ellipsis } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseDialog } from '@/shared/components'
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

const VISIBLE = 3
const open = ref(false)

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
const visible = computed(() => {
  if (options.value.length <= VISIBLE) return options.value
  const first = options.value.slice(0, VISIBLE - 1)
  const chosen = options.value.find(isChosen)
  return !chosen || first.includes(chosen) ? first : [first[0]!, chosen]
})
const hasMore = computed(() => options.value.length > VISIBLE)

function choose({ unit, packageId }: Choice): void {
  open.value = false
  emit('choose', { unit, packageId })
}

const chip =
  'flex min-h-11 min-w-0 flex-1 touch-manipulation flex-col items-center justify-center rounded-xl border px-2 text-sm leading-tight font-semibold focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:opacity-50'
const tone = (option: Choice) => (isChosen(option) ? 'border-primary bg-primary-soft text-primary' : 'border-border bg-surface text-text-body')
</script>

<template>
  <div data-part="units" role="group" aria-label="Unidade ou fardo" class="flex gap-2">
    <button
      v-for="option in visible"
      :key="option.key"
      type="button"
      :class="[chip, tone(option)]"
      :aria-pressed="isChosen(option)"
      :disabled="disabled"
      @click="choose(option)"
    >
      <span class="max-w-full truncate">{{ option.label }}</span>
      <span v-if="option.detail" class="max-w-full truncate text-xs font-normal">{{ option.detail }}</span>
    </button>
    <button
      v-if="hasMore"
      type="button"
      :class="[chip, 'max-w-20 border-border bg-surface text-text-body']"
      aria-haspopup="dialog"
      aria-label="Mais unidades e fardos"
      :disabled="disabled"
      @click="open = true"
    >
      <Ellipsis class="size-4" aria-hidden="true" />
      <span class="text-xs">Mais</span>
    </button>

    <BaseDialog v-if="hasMore" v-model:open="open" title="Unidade ou fardo" :description="item.name" size="sm">
      <div class="flex flex-col gap-2">
        <button
          v-for="option in options"
          :key="option.key"
          type="button"
          class="flex min-h-12 items-center justify-between gap-3 rounded-xl border px-4 py-2 text-left text-sm font-semibold focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          :class="tone(option)"
          :aria-pressed="isChosen(option)"
          @click="choose(option)"
        >
          <span class="min-w-0"
            >{{ option.label }}<span v-if="option.detail" class="block text-xs font-normal">{{ option.detail }}</span></span
          >
          <Check v-if="isChosen(option)" class="size-4 shrink-0" aria-hidden="true" />
        </button>
      </div>
    </BaseDialog>
  </div>
</template>
