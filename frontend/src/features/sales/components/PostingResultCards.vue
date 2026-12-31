<script setup lang="ts">
import { Banknote, CalendarDays, FileText, ReceiptText } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { PostingDetail } from '../types'
import { formatPercent, formatPeriod, itemsLabel, periodDays } from '../utils'

/** The four cards of a stored posting (Sales 42 §7.1). A manual entry never shows the coverage: it
 *  is always whole. */
const { posting } = defineProps<{ posting: PostingDetail }>()

const manual = computed(() => posting.source === 'manual')
const revenue = computed(() => {
  const { percent, total } = posting.coverage.revenue
  if (percent === null) return { value: '—', caption: 'Sem faturamento' }
  const covered = manual.value ? undefined : `${formatPercent(percent)} com ficha ou revenda`
  return { value: formatMoney(total), caption: posting.value_pending ? 'A confirmar' : covered }
})
const productsCaption = computed(() => {
  if (manual.value) return 'Registro manual'
  const ignored = posting.products.filter((product) => product.target_kind === 'ignore').length
  if (ignored === 0) return 'Nenhum ignorado'
  return `${ignored} ${ignored === 1 ? 'ignorado' : 'ignorados'}`
})
</script>

<template>
  <div class="@container">
    <ul data-part="result-cards" class="grid grid-cols-2 gap-3 @3xl:grid-cols-4">
      <li>
        <BaseStatCard label="Faturamento" :value="revenue.value" :caption="revenue.caption" :icon="Banknote" compact fit />
      </li>
      <li>
        <BaseStatCard
          label="Consumo esperado"
          :value="formatMoney(posting.consumption_value)"
          :caption="itemsLabel(posting.items.length)"
          :icon="ReceiptText"
          compact
          fit
        />
      </li>
      <li>
        <BaseStatCard label="Produtos vendidos" :value="posting.products.length" :caption="productsCaption" :icon="FileText" compact />
      </li>
      <li>
        <BaseStatCard
          label="Período"
          :value="periodDays(posting.period_start, posting.period_end)"
          :caption="formatPeriod(posting.period_start, posting.period_end)"
          :icon="CalendarDays"
          compact
        />
      </li>
    </ul>
  </div>
</template>
