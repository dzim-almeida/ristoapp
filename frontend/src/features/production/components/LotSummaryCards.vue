<script setup lang="ts">
import { computed } from 'vue'

import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { AnyLot } from '../types'
import { balancePercent, expiryText, formatDateTime, formatQuantity, isManagerLot, lotPortionsText, managerPortionsText } from '../utils'
import { LOT_BAR, LOT_STATUS_PRESENTATION } from './lot-presentation'

const { lot, now = new Date() } = defineProps<{ lot: AnyLot; now?: Date }>()

// SALDO ATUAL in kg: admin and stockist get the lot with balance (D05); the cook and the device
// see the portions (D03, D04)
const manager = computed(() => (isManagerLot(lot) ? lot : null))
const portionsText = computed(() => (isManagerLot(lot) ? managerPortionsText(lot) : lotPortionsText(lot)))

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
  const rest = isManagerLot(lot) ? lot.remainder_quantity : null
  const remainder = rest && Number(rest) > 0 ? `+ restante de ${quantity(rest)} · ` : ''
  return { value, hint: `${remainder}${labelsNoun(lot.label_count)}` }
})
</script>

<template>
  <!-- D03 to D05: the balance in kg only for admin and stockist; the portions for everyone -->
  <dl data-part="lot-summary" class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
    <div v-if="manager" data-part="lot-balance" class="flex flex-col gap-1 rounded-xl border border-border/80 bg-surface p-5">
      <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Saldo atual</dt>
      <dd class="text-xl font-bold text-text tabular-nums">{{ quantity(manager.balance) }}</dd>
      <dd class="mt-1 h-1 overflow-hidden rounded-full bg-surface-subtle" aria-hidden="true">
        <span :class="['block h-full rounded-full', LOT_BAR[lot.status]]" :style="{ width: `${balancePercent(manager.balance, manager.initial_quantity)}%` }" />
      </dd>
      <dd data-part="lot-portions" class="text-xs text-text-muted">{{ portionsText }}</dd>
    </div>
    <div v-else data-part="lot-portions-card" class="flex flex-col gap-1 rounded-xl border border-border/80 bg-surface p-5">
      <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Porções</dt>
      <dd data-part="lot-portions" class="text-xl font-bold text-text tabular-nums">{{ portionsText }}</dd>
      <dd class="text-xs text-text-muted">em estoque</dd>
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
