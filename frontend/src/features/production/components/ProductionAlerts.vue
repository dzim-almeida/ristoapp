<script setup lang="ts">
import { CircleX, Clock } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseButton } from '@/shared/components'

import { LOTS_ROUTE_NAME } from '../route'
import { LOT_STATUS_TO_URL } from '../schemas/lots-filters.schema'
import type { LotsSummary } from '../types'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const { summary } = defineProps<{ summary: LotsSummary | null }>()

const lotsNoun = (count: number) => (count === 1 ? '1 lote' : `${count} lotes`)
</script>

<template>
  <!-- Preview "Abas e Alertas": two cards, each hidden when zero (Production 08 §9.4) -->
  <div v-if="summary && (summary.expiring_count > 0 || summary.expired_with_balance_count > 0)" class="grid gap-4 md:grid-cols-2">
    <section
      v-if="summary.expiring_count > 0"
      data-part="alert-expiring"
      aria-labelledby="alert-expiring-title"
      class="flex items-center gap-4 rounded-xl border border-amber-border bg-amber-soft p-4"
    >
      <span class="flex size-10 shrink-0 items-center justify-center rounded-lg bg-surface text-amber" aria-hidden="true">
        <Clock class="size-5" />
      </span>
      <div class="min-w-0 flex-1">
        <h2 id="alert-expiring-title" class="text-xs font-semibold tracking-wider text-amber uppercase">Vencem em 24 h</h2>
        <p class="text-sm text-text-body">
          <strong class="text-lg font-bold text-text">{{ lotsNoun(summary.expiring_count) }}</strong>
          {{ summary.expiring_count === 1 ? 'sai' : 'saem' }} primeiro nas próximas saídas
        </p>
      </div>
      <RouterLink v-slot="{ navigate }" :to="{ name: routeName(LOTS_ROUTE_NAME), query: { situacao: LOT_STATUS_TO_URL.expiring } }" custom>
        <BaseButton variant="secondary" size="sm" class="shrink-0" @click="navigate">Ver lotes</BaseButton>
      </RouterLink>
    </section>

    <section
      v-if="summary.expired_with_balance_count > 0"
      data-part="alert-expired"
      aria-labelledby="alert-expired-title"
      class="flex items-center gap-4 rounded-xl border border-danger-border bg-danger-soft p-4"
    >
      <span class="flex size-10 shrink-0 items-center justify-center rounded-lg bg-surface text-danger" aria-hidden="true">
        <CircleX class="size-5" />
      </span>
      <div class="min-w-0 flex-1">
        <h2 id="alert-expired-title" class="text-xs font-semibold tracking-wider text-danger-text uppercase">Vencidos com saldo</h2>
        <p class="text-sm text-text-body">
          <strong class="text-lg font-bold text-text">{{ lotsNoun(summary.expired_with_balance_count) }}</strong>
          {{ summary.expired_with_balance_count === 1 ? 'bloqueado' : 'bloqueados' }} até o descarte
        </p>
      </div>
      <RouterLink v-slot="{ navigate }" :to="{ name: routeName(LOTS_ROUTE_NAME), query: { situacao: LOT_STATUS_TO_URL.expired } }" custom>
        <BaseButton variant="secondary" size="sm" class="shrink-0" @click="navigate">Ver vencidos</BaseButton>
      </RouterLink>
    </section>
  </div>
</template>
