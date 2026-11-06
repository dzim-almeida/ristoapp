<script setup lang="ts">
import { computed } from 'vue'

import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { Lot } from '../types'
import { balancePercent, expiryText, formatDateTime, formatQuantity } from '../utils'
import { LOT_BAR, LOT_STATUS_PRESENTATION } from './lot-presentation'

const { lot, now = new Date() } = defineProps<{ lot: Lot; now?: Date }>()

const quantity = (value: string) => formatQuantity(value, lot.item.unit)
const period = computed(() => {
  const { value, unit } = lot.conservation_mode.shelf_life
  return unit === 'days' ? `${value} ${value === 1 ? 'dia' : 'dias'}` : `${value} ${value === 1 ? 'hora' : 'horas'}`
})
const labelsNoun = (count: number) => (count === 1 ? '1 etiqueta' : `${count} etiquetas`)

const portioning = computed(() => {
  if (lot.portioning === 'whole' || lot.portion_count === null || lot.portion_quantity === null) {
    return { value: 'Lote inteiro', hint: labelsNoun(lot.label_count) }
  }
  const value = `${lot.portion_count} × ${formatDecimal(lot.portion_quantity)} ${UNIT_LABELS[lot.item.unit]}`
  const remainder = lot.remainder_quantity && Number(lot.remainder_quantity) > 0 ? `+ restante de ${quantity(lot.remainder_quantity)} · ` : ''
  return { value, hint: `${remainder}${labelsNoun(lot.label_count)}` }
})
</script>

<template>
  <!-- Frame 535-2: four cards; the balance shows stored and separated (decision 85) -->
  <dl data-part="lot-summary" class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
    <div class="flex flex-col gap-1 rounded-xl border border-border/80 bg-surface p-5">
      <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Saldo atual</dt>
      <dd class="text-xl font-bold text-text tabular-nums">{{ quantity(lot.balance) }}</dd>
      <dd class="mt-1 h-1 overflow-hidden rounded-full bg-surface-subtle" aria-hidden="true">
        <span :class="['block h-full rounded-full', LOT_BAR[lot.status]]" :style="{ width: `${balancePercent(lot.balance, lot.initial_quantity)}%` }" />
      </dd>
      <dd class="text-xs text-text-muted">de {{ quantity(lot.initial_quantity) }} produzidos</dd>
      <dd data-part="stored-separated" class="text-xs text-text-muted">
        Guardado {{ quantity(lot.stored_quantity) }} · Separado {{ quantity(lot.separated_quantity) }}
      </dd>
    </div>
    <div class="flex flex-col gap-1 rounded-xl border border-border/80 bg-surface p-5">
      <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Validade</dt>
      <dd class="text-xl font-bold text-text tabular-nums">{{ formatDateTime(lot.expires_at) }}</dd>
      <dd class="text-xs" :class="LOT_STATUS_PRESENTATION[lot.status].text">{{ expiryText(lot, now) }}</dd>
    </div>
    <div class="flex flex-col gap-1 rounded-xl border border-border/80 bg-surface p-5">
      <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Conservação</dt>
      <dd class="text-xl font-bold text-text">{{ lot.conservation_mode.name }}</dd>
      <dd class="text-xs text-text-muted">{{ lot.conservation_mode.temperature_range }} · prazo de {{ period }}</dd>
    </div>
    <div class="flex flex-col gap-1 rounded-xl border border-border/80 bg-surface p-5">
      <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Porcionamento</dt>
      <dd class="text-xl font-bold text-text">{{ portioning.value }}</dd>
      <dd class="text-xs text-text-muted">{{ portioning.hint }}</dd>
    </div>
  </dl>
</template>
