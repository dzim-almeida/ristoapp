<script setup lang="ts">
import { CircleDollarSign, ClipboardList, Package, TrendingDown, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { LOSS_CAUSE_LABELS } from '../constants'
import type { LossesSummary } from '../types'
import { lossesSinceText, monthText } from '../utils'

/** The cards of the losses tab (H01, H02): the admin sees R$, the stockist the items instead. */
const { summary, loading, error, admin } = defineProps<{
  summary: LossesSummary | null
  loading: boolean
  error: boolean
  admin: boolean
}>()

const ready = computed(() => (error ? null : summary))
const dash = '—'
</script>

<template>
  <div class="@container">
    <ul data-part="losses-summary" class="grid grid-cols-1 gap-4 @xl:grid-cols-2 @4xl:grid-cols-4">
      <li>
        <BaseStatCard
          label="Na semana aberta"
          :value="ready ? ready.open_count : dash"
          :caption="ready ? lossesSinceText(ready) : undefined"
          :icon="ClipboardList"
          tone="brand"
          :loading="loading"
        />
      </li>
      <li v-if="admin">
        <BaseStatCard
          label="Valor na semana"
          :value="ready?.open_value != null ? formatMoney(ready.open_value) : dash"
          caption="pelo custo médio"
          :icon="CircleDollarSign"
          tone="neutral"
          :loading="loading"
        />
      </li>
      <li v-else>
        <BaseStatCard
          label="Insumos com perda"
          :value="ready ? ready.open_items : dash"
          caption="na semana aberta"
          :icon="Package"
          tone="neutral"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Causa mais comum"
          :value="ready?.top_cause ? LOSS_CAUSE_LABELS[ready.top_cause] : dash"
          :caption="ready ? monthText(ready.month) : undefined"
          :icon="TrendingDown"
          tone="neutral"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Maiores que a saída"
          :value="ready ? ready.exceeding_count : dash"
          caption="na última contagem completa"
          :icon="TriangleAlert"
          tone="amber"
          :loading="loading"
        />
      </li>
    </ul>
  </div>
</template>
