<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert } from '@/shared/components'

import type { Coverage, PairingCounts, PairingProduct } from '../types'
import { formatPercent, ignoredShare } from '../utils'

const { coverage, counts, products } = defineProps<{
  coverage: Coverage
  counts: PairingCounts
  products: PairingProduct[]
}>()

const ignored = computed(() => ignoredShare(products))
const pending = computed(() => counts.pending + counts.suggested)
const hasRevenue = computed(() => coverage.revenue.percent !== null)
/** The bar follows the revenue; without it, the units. */
const fill = computed(() => Number((hasRevenue.value ? coverage.revenue.percent : coverage.units.percent) ?? 0))
</script>

<template>
  <section aria-labelledby="coverage-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-6">
    <div class="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
      <div class="flex flex-col gap-0.5">
        <h2 id="coverage-title" class="text-2xs font-semibold tracking-wider text-text-muted uppercase">
          {{ hasRevenue ? 'Cobertura da receita' : 'Cobertura das unidades' }}
        </h2>
        <p class="flex flex-wrap items-end gap-2">
          <span data-part="coverage-main" class="text-3xl font-bold tracking-tight text-text">
            {{ formatPercent(hasRevenue ? coverage.revenue.percent : coverage.units.percent) }}
          </span>
          <span class="pb-0.5 text-sm text-text-muted">{{ hasRevenue ? 'da receita entra na comparação' : 'das unidades entram na comparação' }}</span>
        </p>
      </div>
      <dl class="flex flex-wrap gap-6">
        <div v-if="hasRevenue" class="flex flex-col-reverse gap-0.5">
          <dt class="text-xs text-text-muted">das unidades</dt>
          <dd data-part="coverage-units" class="text-xl font-bold text-text">{{ formatPercent(coverage.units.percent) }}</dd>
        </div>
        <div v-if="hasRevenue" class="flex flex-col-reverse gap-0.5">
          <dt class="text-xs text-text-muted">em Ignorados ({{ ignored.percent }})</dt>
          <dd data-part="coverage-ignored" class="text-xl font-bold text-text">{{ ignored.value }}</dd>
        </div>
        <div class="flex flex-col-reverse gap-0.5">
          <dt class="text-xs text-text-muted">{{ pending === 1 ? 'produto pendente' : 'produtos pendentes' }}</dt>
          <dd data-part="coverage-pending" class="text-xl font-bold text-text">{{ pending }}</dd>
        </div>
      </dl>
    </div>
    <div
      role="progressbar"
      aria-label="Cobertura"
      :aria-valuenow="fill"
      aria-valuemin="0"
      aria-valuemax="100"
      class="h-2 overflow-hidden rounded-full bg-border"
    >
      <div class="h-full rounded-full bg-primary transition-[width] motion-reduce:transition-none" :style="{ width: `${Math.min(100, fill)}%` }" />
    </div>
    <p v-if="!hasRevenue" class="text-xs text-text-muted">Sem o total, a cobertura é mostrada só por unidades.</p>
    <!-- The frame's note, in general words: counters and markers stay in "Ignorar" (Sales 14 text) -->
    <BaseAlert v-if="counts.ignored > 0" :icon="Info" data-part="coverage-note">
      Produtos em Ignorar, como contadores e marcadores, não entram na comparação e ficam fora da cobertura.
    </BaseAlert>
  </section>
</template>
