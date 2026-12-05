<script setup lang="ts">
// The three cards of the period CMV (G03 to G05; Stock-Count 24 §9.2).
import { Check, Clock, Scale } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseBadge } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { NEW_SALES_ROUTE_NAME } from '../constants'
import type { CmvSeal, PeriodCmv } from '../schemas/cmv.schema'
import { daysBetween, percentText } from '../utils'

const { cmv } = defineProps<{ cmv: PeriodCmv }>()
const router = useRouter()

const SEALS: Record<CmvSeal, { label: string; tone: 'success' | 'info' | 'amber'; icon: typeof Check }> = {
  exact: { label: 'Exato', tone: 'success', icon: Check },
  prorated: { label: 'Rateado', tone: 'info', icon: Scale },
  estimated: { label: 'Estimado', tone: 'amber', icon: Clock },
}
const days = computed(() => daysBetween(cmv.start, cmv.end))
const lastValued = computed(() => [...cmv.days].reverse().find((day) => day.value !== null)?.day ?? null)
const sealCaption = computed(() => {
  if (cmv.seal === 'exact') return 'As duas pontas são contagens completas.'
  if (cmv.seal === 'prorated') return 'Uma ponta cai dentro de uma semana já fechada.'
  if (cmv.seal === 'estimated' && lastValued.value) return `Até ${lastValued.value.slice(8, 10)}/${lastValued.value.slice(5, 7)}. Muda quando a próxima contagem fechar.`
  return 'Sem CMV no período.'
})
const salesRoute = computed(() => (router.hasRoute(NEW_SALES_ROUTE_NAME) ? { name: NEW_SALES_ROUTE_NAME } : null))

const CARD = 'flex flex-col gap-1 rounded-2xl border border-border/90 bg-surface p-5 shadow-field'
const LABEL = 'text-2xs font-semibold tracking-wide text-text-muted uppercase'
</script>

<template>
  <dl data-part="cmv-cards" class="grid grid-cols-1 gap-4 md:grid-cols-3">
    <div :class="CARD">
      <div class="flex items-center justify-between gap-2">
        <dt :class="LABEL">CMV do período</dt>
        <BaseBadge v-if="cmv.seal" data-part="cmv-seal" :tone="SEALS[cmv.seal].tone" :icon="SEALS[cmv.seal].icon">{{ SEALS[cmv.seal].label }}</BaseBadge>
      </div>
      <dd data-part="cmv-total" class="text-3xl font-bold text-text tabular-nums">{{ formatMoney(cmv.total) }}</dd>
      <dd data-part="cmv-seal-caption" class="text-xs text-text-muted">{{ sealCaption }}</dd>
    </div>
    <div :class="CARD">
      <dt :class="LABEL">Do faturamento</dt>
      <dd data-part="cmv-percent" class="text-3xl font-bold text-text tabular-nums">{{ cmv.cmv_percent === null ? '—' : percentText(cmv.cmv_percent) }}</dd>
      <dd v-if="cmv.revenue !== null" data-part="cmv-revenue" class="text-xs text-text-muted">{{ formatMoney(cmv.revenue) }} em {{ days }} {{ days === 1 ? 'dia' : 'dias' }} de vendas</dd>
      <dd v-else data-part="cmv-revenue" class="flex flex-wrap items-center gap-x-2 text-xs text-text-muted">
        sem faturamento para comparar
        <RouterLink v-if="salesRoute" :to="salesRoute" data-part="post-sales" class="font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none">Lançar vendas</RouterLink>
      </dd>
    </div>
    <div :class="CARD">
      <dt :class="LABEL">Dias não exatos</dt>
      <dd data-part="cmv-inexact" class="text-3xl font-bold text-text tabular-nums">{{ cmv.inexact_days }} de {{ days }}</dd>
      <dd data-part="cmv-inexact-value" class="text-xs text-text-muted tabular-nums">{{ formatMoney(cmv.inexact_value) }}</dd>
    </div>
  </dl>
</template>
