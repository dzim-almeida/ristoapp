<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed } from 'vue'
import type { RouteLocationRaw } from 'vue-router'

import { BaseAlert, BaseLink } from '@/shared/components'

import type { Preview, PreviewWarning } from '../types'
import { dayMonth as day, joinNames } from '../utils'
import OverlapNotice from './OverlapNotice.vue'

const { preview, revenueRoute = null } = defineProps<{
  preview: Preview
  /** The way back to the manual entry, to inform the total; null for a file (Sales 29 §8.2). */
  revenueRoute?: RouteLocationRaw | null
}>()

const sameSales = defineModel<boolean>('sameSales', { default: false })

const dayMonth = (iso: string) => {
  const moment = new Date(iso)
  return `${String(moment.getDate()).padStart(2, '0')}/${String(moment.getMonth() + 1).padStart(2, '0')}`
}

const namesOf = (code: PreviewWarning['code']) => preview.warnings.filter((warning) => warning.code === code).map((warning) => warning.name)
const recipes = computed(() => namesOf('RECIPE_INACTIVE'))
const inactiveItems = computed(() => namesOf('ITEM_INACTIVE'))
const notResale = computed(() => namesOf('ITEM_NOT_RESALE'))
const hasWarnings = computed(() => preview.warnings.length > 0)
const noValue = computed(() => preview.coverage.revenue.percent === null)
const closedText = computed(() => {
  const days = preview.closed_days.map(day)
  if (days.length === 0) return null
  return days.length === 1
    ? `${days[0]} está marcado como dia sem vendas. Ao confirmar o lançamento, a marcação é desfeita.`
    : `${joinNames(days)} estão marcados como dias sem vendas. Ao confirmar o lançamento, as marcações são desfeitas.`
})
// The frame K02: the sales only compare, so an inactive recipe "counts" (Sales 21)
const recipesText = computed(() =>
  recipes.value.length === 1
    ? `Fichas inativas: 1 prato usa ficha inativa e conta mesmo assim (${recipes.value[0]}).`
    : `Fichas inativas: ${recipes.value.length} pratos usam ficha inativa e contam mesmo assim (${joinNames(recipes.value)}).`,
)
</script>

<template>
  <div
    v-if="preview.overlaps.length || preview.reversed_postings.length || hasWarnings || closedText || noValue"
    class="flex flex-col gap-4"
  >
    <!-- Only warnings: the admin decides (decisions 12, 23 and 24) -->
    <OverlapNotice
      v-model:same-sales="sameSales"
      :period="preview.period"
      :overlaps="preview.overlaps"
      :total="preview.overlaps_total"
      consequence
    />
    <BaseAlert v-for="reversed in preview.reversed_postings" :key="reversed.posting_id" tone="warning" data-part="reversed">
      Este arquivo já foi lançado em {{ dayMonth(reversed.confirmed_at) }} e cancelado em {{ dayMonth(reversed.reversed_at) }}.
    </BaseAlert>
    <BaseAlert v-if="closedText" tone="neutral" :icon="Info" live data-part="closed-days">{{ closedText }}</BaseAlert>
    <BaseAlert v-if="noValue" tone="neutral" :icon="Info" live data-part="no-value">
      Este lançamento não tem valor de venda. O CMV % das contagens desses dias não vai aparecer.
      <BaseLink v-if="revenueRoute" :to="revenueRoute" variant="inline" size="sm">Informar o valor</BaseLink>
    </BaseAlert>
    <BaseAlert v-if="hasWarnings" tone="neutral" :icon="Info" data-part="inactive">
      <p v-if="recipes.length">{{ recipesText }} Inativar a ficha não desfaz uma venda que aconteceu.</p>
      <p v-if="inactiveItems.length">Itens de revenda inativos contam mesmo assim: {{ joinNames(inactiveItems) }}.</p>
      <p v-if="notResale.length">Itens que deixaram de ser de revenda contam mesmo assim: {{ joinNames(notResale) }}.</p>
    </BaseAlert>
  </div>
</template>
