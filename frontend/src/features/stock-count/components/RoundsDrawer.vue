<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge, BaseDrawer, BaseSkeleton } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { useRounds } from '../composables/useRounds'
import { UNIT_LABELS } from '../constants'
import type { ResultItem, Unit } from '../types'
import { formatDate, instantTime } from '../utils'

const props = defineProps<{ executionId: string; item: Pick<ResultItem, 'id' | 'item'> | null }>()
const open = defineModel<boolean>('open', { default: false })

const rounds = useRounds(
  computed(() => props.executionId),
  computed(() => (open.value ? (props.item?.id ?? null) : null)),
)
const sorted = computed(() => [...(rounds.data.value ?? [])].sort((a, b) => b.number - a.number))
/** "12 L", "3 Caixa com 12 un": the unit with the label of the rest of the screen (UNIT_LABELS). */
const part = (measurement: { quantity: string; unit: Unit | null; package: { name: string } | null }) =>
  `${formatDecimal(measurement.quantity)} ${measurement.package ? measurement.package.name : measurement.unit ? UNIT_LABELS[measurement.unit] : ''}`
</script>

<template>
  <BaseDrawer v-model:open="open" :title="`Rodadas de ${item?.item.name ?? ''}`" description="Da mais nova para a mais antiga." side="right" width="lg" variant="panel">
    <div v-if="rounds.isPending.value" class="flex flex-col gap-3" aria-busy="true">
      <BaseSkeleton v-for="n in 2" :key="n" width="w-full" height="h-32" />
    </div>
    <p v-else-if="rounds.isError.value" class="text-sm text-text-muted">Não foi possível carregar as rodadas.</p>
    <ol v-else class="flex flex-col gap-3">
      <li v-for="round in sorted" :key="round.number" data-part="round" class="flex flex-col gap-2 rounded-xl border border-border p-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h3 class="font-semibold text-text">Rodada {{ round.number }}</h3>
          <BaseBadge :tone="round.status === 'superseded' ? 'neutral' : 'success'" shape="pill" size="sm" uppercase dot>
            {{ round.status === 'superseded' ? 'Substituída' : 'Em vigor' }}
          </BaseBadge>
        </div>
        <p data-part="round-origin" class="text-sm text-text-body">
          {{ round.kind === 'initial' ? 'Contagem inicial' : `Recontagem pedida por ${round.requested_by_name}: "${round.request_reason}"` }}
        </p>
        <p class="text-xs text-text-muted">
          Esperado na referência: {{ formatDecimal(round.reference_balance) }} · {{ formatDate(round.reference_taken_at) }} às {{ instantTime(round.reference_taken_at) }}
        </p>
        <ul class="flex flex-col gap-1 text-sm">
          <li v-for="measurement in round.measurements" :key="measurement.id" class="flex justify-between gap-3">
            <span data-part="round-part" class="text-text">{{ part(measurement) }}</span>
            <span class="text-text-muted">{{ measurement.created_by_name }}</span>
          </li>
          <li v-if="round.measurements.length === 0" class="text-text-muted">Sem medições.</li>
        </ul>
      </li>
    </ol>
  </BaseDrawer>
</template>
