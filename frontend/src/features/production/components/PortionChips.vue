<script setup lang="ts">
import { BaseTooltip } from '@/shared/components'

import type { LotPortion, Unit } from '../types'
import { formatQuantity } from '../utils'
import { PORTION_STATUS_PRESENTATION } from './lot-presentation'

const { portions, unit, blocked } = defineProps<{
  portions: LotPortion[]
  unit: Unit
  /** Why no portion can be chosen ("Lote vencido"): every chip is off (production review R17). */
  blocked?: string
}>()

/** Numbers of the chosen portions. */
const chosen = defineModel<number[]>({ required: true })

// Only a stored portion is separated; the others say why not (Production 09 §9.1)
const REASONS: Record<string, string> = {
  separated: 'Já separada',
  used: 'Usada',
  replaced: 'Etiqueta substituída: use a da sobra',
  label_pending: 'Imprima a etiqueta da sobra antes',
}

function toggle(number: number): void {
  chosen.value = chosen.value.includes(number) ? chosen.value.filter((value) => value !== number) : [...chosen.value, number].sort((a, b) => a - b)
}

/** A stored portion is only off when the whole lot is blocked. */
const reason = (portion: LotPortion) =>
  portion.status === 'stored' && blocked ? blocked : (REASONS[portion.status] ?? PORTION_STATUS_PRESENTATION[portion.status].label)

const short = (label: string) => label.replace(/ de \d+$/, '')
</script>

<template>
  <ul class="flex flex-wrap gap-2" aria-label="Porções do lote">
    <li v-for="portion in portions" :key="portion.id">
      <button
        v-if="portion.status === 'stored' && !blocked"
        type="button"
        data-part="portion-chip"
        :aria-pressed="chosen.includes(portion.number)"
        :class="[
          'flex min-w-24 flex-col items-start rounded-xl border px-3 py-2 text-left transition-colors focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none',
          chosen.includes(portion.number) ? 'border-primary bg-primary-soft' : 'border-border bg-surface hover:border-border-strong',
        ]"
        @click="toggle(portion.number)"
      >
        <span class="text-sm font-semibold text-text">{{ short(portion.label) }}</span>
        <span class="text-xs text-text-body">{{ formatQuantity(portion.quantity, unit) }}</span>
      </button>
      <BaseTooltip v-else :text="reason(portion)">
        <button
          type="button"
          data-part="portion-chip"
          aria-disabled="true"
          :aria-label="`${short(portion.label)}: ${reason(portion)}`"
          class="flex min-w-24 cursor-not-allowed flex-col items-start rounded-xl border border-border bg-surface-subtle px-3 py-2 text-left focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          @click.prevent
        >
          <span class="text-sm font-semibold text-text-muted">{{ short(portion.label) }}</span>
          <span class="text-xs text-text-muted">
            {{ portion.status === 'stored' ? formatQuantity(portion.quantity, unit) : PORTION_STATUS_PRESENTATION[portion.status].label }}
          </span>
        </button>
      </BaseTooltip>
    </li>
  </ul>
</template>
