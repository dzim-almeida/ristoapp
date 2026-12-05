<script setup lang="ts">
// The notices of the seal (G04, G05; Stock-Count 24 §9.3): which days are prorated and which are
// estimated, and how much they weigh.
import { Clock, Scale } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseAlert } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { OVERVIEW_ROUTE_NAME } from '../constants'
import type { CmvDay, PeriodCmv } from '../schemas/cmv.schema'
import { sumMoney } from '../utils'

const { cmv } = defineProps<{ cmv: PeriodCmv }>()
const router = useRouter()

const short = (day: string) => `${day.slice(8, 10)}/${day.slice(5, 7)}`
const list = (days: string[]) => (days.length === 1 ? days[0]! : `${days.slice(0, -1).join(', ')} e ${days.at(-1)}`)
const total = (days: CmvDay[]) => formatMoney(sumMoney(days.map((day) => day.value ?? '0')))
const plural = (count: number) => `${count} ${count === 1 ? 'dia' : 'dias'}`

const prorated = computed(() => cmv.days.filter((day) => day.status === 'prorated'))
const estimated = computed(() => cmv.days.filter((day) => day.status === 'estimated'))
/** "O dia 30/11 vem de uma semana que começou em 29/11." for each window that crosses an end. */
const proratedText = computed(() => {
  const lines = cmv.windows
    .map((window) => ({ window, days: prorated.value.filter((day) => day.day >= window.first_day && day.day <= window.last_day).map((day) => short(day.day)) }))
    .filter((entry) => entry.days.length > 0)
    .map(({ window, days }) => `${days.length === 1 ? 'O dia' : 'Os dias'} ${list(days)} ${days.length === 1 ? 'vem' : 'vêm'} de uma semana que começou em ${short(window.first_day)}.`)
  return `${lines.join(' ')} A soma dos dias dela bate com o CMV da semana.`
})
const overview = computed(() => (router.hasRoute(OVERVIEW_ROUTE_NAME) ? { name: OVERVIEW_ROUTE_NAME } : null))
</script>

<template>
  <BaseAlert
    v-if="prorated.length > 0"
    data-part="notice-prorated"
    tone="neutral"
    :icon="Scale"
    :title="`Rateado: ${plural(prorated.length)} ${prorated.length === 1 ? 'não é exato' : 'não são exatos'} (${total(prorated)})`"
  >
    {{ proratedText }}
  </BaseAlert>
  <BaseAlert
    v-if="estimated.length > 0"
    data-part="notice-estimated"
    tone="warning"
    :icon="Clock"
    :title="`Estimado: ${plural(estimated.length)} depois da última contagem completa (${total(estimated)})`"
  >
    {{ list(estimated.map((day) => short(day.day))) }} {{ estimated.length === 1 ? 'usa' : 'usam' }} a parte conhecida de cada dia e a média diária da última semana. Serve
    para tendência, não para cobrar um dia.
    <template v-if="overview" #actions>
      <RouterLink :to="overview" data-part="see-counts" class="text-sm font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none">Ver contagens</RouterLink>
    </template>
  </BaseAlert>
</template>
