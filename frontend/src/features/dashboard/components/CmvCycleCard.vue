<script setup lang="ts">
// The CMV card of the financial section (Dashboard 08 §7.3, frames D1 and R2): the real CMV of the
// cycle, its calculation and the cycle filter of the card
import { BaseBadge } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { CmvBlock } from '../schemas/financial.schema'
import type { CycleRef } from '../types'
import { formatDay, formatLocalDayMonth, formatSignedMoney, isNegativeValue, isZeroValue } from '../utils'

import CycleSelect from './CycleSelect.vue'
import VariationLine from './VariationLine.vue'

const props = defineProps<{ cmv: CmvBlock; cycles: CycleRef[] }>()
const emit = defineEmits<{ select: [executionId: string | undefined] }>()

const cutDay = (day: string) => formatDay(day)
</script>

<template>
  <article class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex items-start justify-between gap-3">
      <div class="flex flex-col gap-1">
        <h3 class="text-base font-semibold text-text">CMV do período</h3>
        <p class="text-sm text-text-muted">CMV Real do ciclo: o que saiu do estoque.</p>
      </div>
      <CycleSelect :cycles="props.cycles" :selected="props.cmv.cycle.execution_id" @select="(id) => emit('select', id)" />
    </div>

    <div class="flex flex-col gap-2">
      <div class="flex items-center gap-2">
        <span class="h-0.5 w-6 bg-chart-real" aria-hidden="true" />
        <p class="text-xs font-semibold tracking-wide text-text-muted uppercase">CMV REAL</p>
        <BaseBadge v-if="props.cmv.revision" tone="amber" size="sm" :title="props.cmv.revision.reason ?? undefined">
          revisado em {{ formatLocalDayMonth(props.cmv.revision.at) }}
        </BaseBadge>
      </div>
      <p class="text-3xl font-bold text-chart-real">{{ formatSignedMoney(props.cmv.value) }}</p>
      <VariationLine
        :variation="props.cmv.variation"
        :no-comparison="props.cmv.no_comparison"
        :label="props.cmv.previous_value ? `ciclo anterior: ${formatMoney(props.cmv.previous_value)}` : 'vs. ciclo anterior'"
      />
      <p v-if="isNegativeValue(props.cmv.value)" class="text-sm text-text-muted">Sobra maior que o consumo do ciclo</p>
    </div>

    <div class="flex flex-col gap-3 border-t border-divider pt-4">
      <p class="text-xs font-semibold tracking-wide text-text-muted uppercase">Como o CMV foi calculado</p>
      <dl class="grid grid-cols-1 gap-2 text-sm sm:grid-cols-2">
        <div class="flex justify-between gap-3">
          <dt class="text-text-body">Saldo inicial <span class="text-text-muted">· no corte de {{ cutDay(props.cmv.cycle.start_day) }}</span></dt>
          <dd class="font-medium text-text">{{ formatMoney(props.cmv.calculation.opening_value) }}</dd>
        </div>
        <div class="flex justify-between gap-3">
          <dt class="text-text-body">+ Compras recebidas <span class="text-text-muted">· entradas do ciclo</span></dt>
          <dd class="font-medium text-text">{{ formatMoney(props.cmv.calculation.purchases_value) }}</dd>
        </div>
        <div v-if="!isZeroValue(props.cmv.calculation.initial_balances_value)" class="flex justify-between gap-3">
          <dt class="text-text-body">+ Saldos iniciais <span class="text-text-muted">· lançados no ciclo</span></dt>
          <dd class="font-medium text-text">{{ formatMoney(props.cmv.calculation.initial_balances_value) }}</dd>
        </div>
        <div class="flex justify-between gap-3">
          <dt class="text-text-body">− Saldo final <span class="text-text-muted">· no corte de {{ cutDay(props.cmv.cycle.end_day) }}</span></dt>
          <dd class="font-medium text-text">{{ formatMoney(props.cmv.calculation.closing_value) }}</dd>
        </div>
      </dl>
      <div class="flex items-center justify-between gap-3 rounded-lg bg-danger-soft px-3 py-2">
        <p class="text-sm font-semibold text-danger-text">= CMV Real <span class="font-normal text-text-muted">· soma do ciclo</span></p>
        <p class="font-bold text-chart-real">{{ formatSignedMoney(props.cmv.value) }}</p>
      </div>
    </div>
  </article>
</template>
