<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import type { ImportResult, Overlap, PostingPeriod, Preview, PreviewWarning } from '../types'
import { dayMonth as day, joinNames } from '../utils'
import MissingValueNotice from './MissingValueNotice.vue'
import OverlapNotice from './OverlapNotice.vue'
import SkippedRowsDialog from './SkippedRowsDialog.vue'
import UnreadValuesNotice from './UnreadValuesNotice.vue'

const {
  manual,
  imported = null,
  preview = null,
  period,
  overlaps = [],
  overlapsTotal = 0,
  revenue,
} = defineProps<{
  manual: boolean
  /** The file read; null in the manual entry. */
  imported?: ImportResult | null
  preview?: Preview | null
  period: PostingPeriod | null
  overlaps?: Overlap[]
  overlapsTotal?: number
  /** The revenue of the report or typed; null when there is none. */
  revenue: string | null
}>()

const emit = defineEmits<{
  informRevenue: []
  chooseColumn: []
  seeConsumption: []
}>()

/** Born unmarked, never on their own (Sales 29 D2; Sales 32). */
const sameSales = defineModel<boolean>('sameSales', { default: false })
const valueConfirmed = defineModel<boolean>('valueConfirmed', { default: false })

const dayMonth = (iso: string) => {
  const moment = new Date(iso)
  return `${String(moment.getDate()).padStart(2, '0')}/${String(moment.getMonth() + 1).padStart(2, '0')}`
}

const reversed = computed(() => (manual ? [] : (imported?.reversed_postings ?? [])))
const closedText = computed(() => {
  const days = (preview?.closed_days ?? []).map(day)
  if (days.length === 0) return null
  return days.length === 1
    ? `${days[0]} está marcado como dia sem vendas. Ao lançar, a marcação é desfeita.`
    : `${joinNames(days)} estão marcados como dias sem vendas. Ao lançar, as marcações são desfeitas.`
})

// A file without any value, or a manual entry without the total (decision 219)
const noRevenue = computed(() => revenue === null && (manual || (imported !== null && !imported.value_question)))

const costless = computed(() => (preview?.items ?? []).filter((item) => item.unit_cost === null).map((item) => item.name))
const costlessText = computed(() => {
  const names = costless.value
  if (names.length === 0) return null
  return names.length === 1
    ? `1 insumo está sem custo e entra como zero no consumo esperado: ${names[0]}.`
    : `${names.length} insumos estão sem custo e entram como zero no consumo esperado: ${joinNames(names)}.`
})

const namesOf = (code: PreviewWarning['code']) => (preview?.warnings ?? []).filter((warning) => warning.code === code).map((warning) => warning.name)
const recipes = computed(() => namesOf('RECIPE_INACTIVE'))
const inactiveItems = computed(() => namesOf('ITEM_INACTIVE'))
const notResale = computed(() => namesOf('ITEM_NOT_RESALE'))
const recipesText = computed(() =>
  recipes.value.length === 1
    ? `1 ficha inativa conta mesmo assim: ${recipes.value[0]}.`
    : `${recipes.value.length} fichas inativas contam mesmo assim: ${joinNames(recipes.value)}.`,
)
</script>

<template>
  <!-- The order of §8.4; each one only when it exists -->
  <div data-part="notices" class="flex flex-col gap-4 empty:hidden">
    <SkippedRowsDialog v-if="!manual && imported" :rows="imported.skipped" />
    <UnreadValuesNotice v-if="!manual && imported" :rows="imported.rows" />
    <MissingValueNotice
      v-if="preview && preview.missing_value.count > 0"
      v-model:confirmed="valueConfirmed"
      :missing="preview.missing_value"
      :revenue="preview.coverage.revenue.total"
    />
    <OverlapNotice v-if="period" v-model:same-sales="sameSales" :period="period" :overlaps="overlaps" :total="overlapsTotal" />
    <BaseAlert v-for="posting in reversed" :key="posting.posting_id" tone="neutral" :icon="Info" data-part="reversed">
      Este arquivo já foi lançado em {{ dayMonth(posting.confirmed_at) }} e cancelado em {{ dayMonth(posting.reversed_at) }}.
    </BaseAlert>
    <BaseAlert v-if="closedText" tone="neutral" :icon="Info" live data-part="closed-days">{{ closedText }}</BaseAlert>
    <BaseAlert v-if="noRevenue" tone="neutral" :icon="Info" live data-part="no-value">
      <div class="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p>Este lançamento não tem faturamento. O consumo esperado continua valendo.</p>
        <BaseButton v-if="manual" variant="secondary" size="sm" class="shrink-0" @click="emit('informRevenue')">Informar o faturamento</BaseButton>
        <BaseButton v-else variant="secondary" size="sm" class="shrink-0" @click="emit('chooseColumn')">Escolher a coluna</BaseButton>
      </div>
    </BaseAlert>
    <BaseAlert v-if="costlessText" tone="neutral" :icon="Info" data-part="costless">
      <div class="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p>{{ costlessText }}</p>
        <BaseButton variant="secondary" size="sm" class="shrink-0" @click="emit('seeConsumption')">Ver consumo</BaseButton>
      </div>
    </BaseAlert>
    <BaseAlert v-if="preview && preview.warnings.length > 0" tone="neutral" :icon="Info" data-part="inactive">
      <p v-if="recipes.length">{{ recipesText }}</p>
      <p v-if="inactiveItems.length">Itens de revenda inativos contam mesmo assim: {{ joinNames(inactiveItems) }}.</p>
      <p v-if="notResale.length">Itens que deixaram de ser de revenda contam mesmo assim: {{ joinNames(notResale) }}.</p>
    </BaseAlert>
  </div>
</template>
