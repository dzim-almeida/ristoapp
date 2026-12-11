<script setup lang="ts">
import { CircleDollarSign } from '@lucide/vue'
import { computed } from 'vue'

import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { Order } from '../types'

const { order } = defineProps<{ order: Order }>()

const unit = computed(() => UNIT_LABELS[order.unit])
const perUnit = (value: string | null | undefined) => (value == null ? '—' : `R$ ${formatDecimal(value, { minPlaces: 2, maxPlaces: 2 })} / ${unit.value}`)
</script>

<template>
  <!-- No frame (decision 7): admin and stockist, closed orders only (decisions 26, D4) -->
  <section data-part="cost-card" aria-labelledby="cost-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <header class="flex items-center gap-3">
      <span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary text-white">
        <CircleDollarSign class="size-5" aria-hidden="true" />
      </span>
      <h2 id="cost-title" class="text-base font-semibold text-text">Custos da produção</h2>
    </header>
    <dl v-if="order.status === 'completed'" class="mt-4 grid gap-4 sm:grid-cols-2">
      <div data-part="real-cost" class="rounded-xl bg-surface-muted p-4">
        <dt class="text-xs font-semibold tracking-wider text-text-muted uppercase">Custo real</dt>
        <dd class="mt-1 text-2xl font-bold text-text tabular-nums">{{ formatMoney(order.real_cost ?? null) }}</dd>
        <dd class="text-xs text-text-body tabular-nums">{{ perUnit(order.real_unit_cost) }}</dd>
        <dd v-if="order.real_missing_cost" data-part="real-missing-cost" class="mt-2 text-2xs font-semibold text-amber">
          Custo incompleto: algum insumo está sem custo e contou como zero.
        </dd>
      </div>
      <div data-part="theoretical-cost" class="rounded-xl bg-surface-muted p-4">
        <dt class="text-xs font-semibold tracking-wider text-text-muted uppercase">Custo teórico da ficha</dt>
        <dd class="mt-1 text-2xl font-bold text-text tabular-nums">{{ formatMoney(order.theoretical_cost ?? null) }}</dd>
        <dd class="text-xs text-text-body tabular-nums">{{ perUnit(order.theoretical_unit_cost) }}</dd>
        <dd class="mt-2 text-2xs text-text-muted">Só insumos, sem mão de obra.</dd>
        <dd v-if="order.theoretical_missing_cost" data-part="missing-cost" class="mt-1 text-2xs text-amber">
          Algum insumo da ficha está sem custo registrado.
        </dd>
      </div>
    </dl>
    <dl v-else class="mt-4">
      <div data-part="loss-cost" class="rounded-xl bg-surface-muted p-4">
        <dt class="text-xs font-semibold tracking-wider text-text-muted uppercase">Valor da perda</dt>
        <dd class="mt-1 text-2xl font-bold text-danger-text tabular-nums">{{ formatMoney(order.loss_cost ?? null) }}</dd>
      </div>
    </dl>
  </section>
</template>
