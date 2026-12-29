<script setup lang="ts">
import { computed } from 'vue'

import { BaseCard, BaseProgress } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

const { received, total, pending, ordersToReceive, estimatedTotal, receivedTotal } = defineProps<{
  received: number
  total: number
  pending: number
  ordersToReceive: number
  estimatedTotal: string
  receivedTotal: string
}>()

const detail = computed(() => {
  const parts = []
  if (pending > 0) parts.push(`${pending} ${pending === 1 ? 'pendente' : 'pendentes'}`)
  if (ordersToReceive > 0) parts.push(`${ordersToReceive} ${ordersToReceive === 1 ? 'entrega a receber' : 'entregas a receber'}`)
  return parts.length > 0 ? `· ${parts.join(' · ')}` : ''
})
</script>

<template>
  <BaseCard>
    <div class="flex flex-col gap-4 lg:flex-row lg:items-center lg:gap-6" data-part="summary">
      <div class="flex min-w-0 flex-1 flex-col gap-2">
        <p class="text-sm text-text-muted">
          <span class="font-bold text-text" data-part="progress-text">{{ received }} de {{ total }} {{ total === 1 ? 'insumo recebido' : 'insumos recebidos' }}</span>
          <span v-if="detail" class="ml-1" data-part="progress-detail">{{ detail }}</span>
        </p>
        <BaseProgress :value="received" :max="Math.max(total, 1)" tone="success" :label="`Progresso do recebimento: ${received} de ${total} insumos`" />
      </div>
      <div class="hidden h-10 w-px bg-divider lg:block" aria-hidden="true" />
      <div data-part="estimated">
        <p class="text-2xs font-semibold uppercase tracking-wide text-text-muted">Estimado na compra</p>
        <p class="text-lg font-bold text-text tabular-nums">{{ formatMoney(estimatedTotal) }}</p>
      </div>
      <div class="hidden h-10 w-px bg-divider lg:block" aria-hidden="true" />
      <div data-part="received-total">
        <p class="text-2xs font-semibold uppercase tracking-wide text-text-muted">Recebido até agora</p>
        <p class="text-lg font-bold text-text tabular-nums">{{ formatMoney(receivedTotal) }}</p>
      </div>
    </div>
  </BaseCard>
</template>
