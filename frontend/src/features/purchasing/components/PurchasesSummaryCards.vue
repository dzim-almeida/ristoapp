<script setup lang="ts">
import { Banknote, FileText, ShoppingCart, Truck } from '@lucide/vue'

import { BaseButton, BaseStatCard, type IconTileTone } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { SUMMARY_ERROR_TEXT } from '../constants'
import type { PurchasesSummary } from '../types'

const { summary = null, loading = false, error = false } = defineProps<{
  summary?: PurchasesSummary | null
  loading?: boolean
  /** The numbers could not be read: the cards show "—" and the list below keeps working. */
  error?: boolean
}>()

const emit = defineEmits<{ retry: [] }>()

/** Label, value and icon only, in the order of the frame (Q-F3 B: no caption, no shortcut); the tone colors the icon: green for money, amber for what waits, gray for counts. */
const cards = (): { label: string; value: string | number; icon: typeof Banknote; tone: IconTileTone }[] => [
  { label: 'Valor de compras no mês', value: summary && !error ? formatMoney(summary.purchased_total) : '—', icon: Banknote, tone: 'success' },
  { label: 'Compras concluídas', value: summary && !error ? summary.placed_count : '—', icon: ShoppingCart, tone: 'neutral' },
  { label: 'Aguardando recebimento', value: summary && !error ? summary.awaiting_receipt_count : '—', icon: Truck, tone: 'amber' },
  { label: 'Rascunhos abertos', value: summary && !error ? summary.draft_count : '—', icon: FileText, tone: 'neutral' },
]
</script>

<template>
  <div class="flex flex-col gap-3" data-part="summary-cards">
    <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <BaseStatCard v-for="card in cards()" :key="card.label" :label="card.label" :value="card.value" :icon="card.icon" :tone="card.tone" :loading="loading" />
    </div>
    <p v-if="error" class="flex flex-wrap items-center gap-2 text-sm text-text-muted" role="alert">
      {{ SUMMARY_ERROR_TEXT }}
      <BaseButton variant="ghost" size="sm" @click="emit('retry')">Tentar novamente</BaseButton>
    </p>
  </div>
</template>
