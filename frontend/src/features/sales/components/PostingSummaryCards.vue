<script setup lang="ts">
import { Ban, Banknote, CircleCheck, Link2, ListChecks, ReceiptText } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard, type IconTileTone } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { Coverage, PairingCounts } from '../types'
import { formatPercent, itemsLabel } from '../utils'

const {
  manual,
  revenue,
  missing = 0,
  counts,
  coverage,
  suggested = 0,
  ignoredValue = null,
  lines = 0,
  missingQuantities = 0,
  consumption = null,
  items = 0,
  calculating = false,
} = defineProps<{
  manual: boolean
  /** The revenue read or typed, as decimal text; null without any. */
  revenue: string | null
  /** Products still without value to confirm (Sales 31). */
  missing?: number
  counts?: PairingCounts
  coverage?: Coverage
  suggested?: number
  /** "R$ 0,15": the revenue in "Ignorar". */
  ignoredValue?: string | null
  // the manual entry
  lines?: number
  missingQuantities?: number
  consumption?: string | null
  items?: number
  calculating?: boolean
}>()

type Card = { key: string; label: string; value: string | number; caption: string; icon: typeof Banknote; tone: IconTileTone }

const share = computed(() => {
  if (!coverage) return ''
  const hasRevenue = coverage.revenue.percent !== null
  return hasRevenue
    ? `${formatPercent(coverage.revenue.percent)} do faturamento com ficha ou revenda`
    : `${formatPercent(coverage.units.percent)} das unidades com ficha ou revenda`
})

const cards = computed<Card[]>(() => {
  if (manual) {
    return [
      {
        key: 'revenue',
        label: 'Faturamento informado',
        value: revenue === null ? '—' : formatMoney(revenue),
        caption: revenue === null ? 'Opcional: digite o total do caixa' : 'Confira com o total do caixa',
        icon: Banknote,
        tone: 'neutral',
      },
      {
        key: 'lines',
        label: 'Itens vendidos',
        value: lines,
        caption: missingQuantities > 0 ? `${missingQuantities} sem quantidade` : 'Todos com quantidade',
        icon: ListChecks,
        tone: 'neutral',
      },
      {
        key: 'consumption',
        label: 'Consumo esperado',
        value: consumption === null ? '—' : formatMoney(consumption),
        caption: itemsLabel(items),
        icon: ReceiptText,
        tone: 'neutral',
      },
    ]
  }
  const pending = (counts?.pending ?? 0) + (counts?.suggested ?? 0)
  const ignored = counts?.ignored ?? 0
  let revenueCaption = 'Confira com o total do caixa'
  if (revenue === null) revenueCaption = 'O arquivo não tem valores'
  else if (missing > 0) revenueCaption = missing === 1 ? 'Sem 1 produto' : `Sem ${missing} produtos`
  let pendingCaption = ignored > 0 ? 'Nada a ligar' : 'Tudo ligado'
  if (pending > 0) pendingCaption = suggested > 0 ? `${suggested} com sugestão` : 'Nenhum com sugestão'
  return [
    { key: 'revenue', label: 'Faturamento lido', value: revenue === null ? '—' : formatMoney(revenue), caption: revenueCaption, icon: Banknote, tone: 'neutral' },
    { key: 'linked', label: 'Produtos prontos', value: counts?.linked ?? 0, caption: share.value, icon: CircleCheck, tone: 'success' },
    { key: 'pending', label: 'Produtos a ligar', value: pending, caption: pendingCaption, icon: Link2, tone: pending > 0 ? 'amber' : 'neutral' },
    {
      key: 'ignored',
      label: 'Ignorados',
      value: ignored,
      caption: ignored > 0 && ignoredValue ? `${ignoredValue} do faturamento` : 'Nenhum',
      icon: Ban,
      tone: 'neutral',
    },
  ]
})
</script>

<template>
  <ul
    data-part="summary-cards"
    aria-label="Resumo do relatório"
    :aria-busy="calculating || undefined"
    :class="['grid grid-cols-2 gap-3 transition-opacity motion-reduce:transition-none sm:gap-4', manual ? 'sm:grid-cols-3 max-sm:*:last:col-span-2' : 'xl:grid-cols-4', calculating && 'opacity-60']"
  >
    <li v-for="card in cards" :key="card.key" :data-card="card.key" tabindex="-1" class="rounded-xl outline-none focus-visible:ring-4 focus-visible:ring-focus-ring">
      <BaseStatCard :label="card.label" :value="card.value" :caption="card.caption" :icon="card.icon" :tone="card.tone" compact fit>
        <!-- Whole, in as many lines as it takes: the share of the revenue does not fit in one -->
        <template #caption><p class="text-text-muted">{{ card.caption }}</p></template>
      </BaseStatCard>
    </li>
  </ul>
</template>
