<script setup lang="ts">
// "Onde a diferença se concentra" (Stock-Count 67 §6.3): shortages and surpluses by group of the count and by
// category, never offset. An item in two groups counts in both, so no total of the groups is shown.
import { computed } from 'vue'

import type { ResultItem } from '../types'
import { barShare, differencePlaces, formatSigned, REPORT_TOP, type DifferenceRow } from '../utils'
import ReportBars from './ReportBars.vue'
import ReportBlock from './ReportBlock.vue'

const { items, loading, error } = defineProps<{ items: ResultItem[]; loading: boolean; error: boolean }>()
defineEmits<{ retry: [] }>()

const places = computed(() => differencePlaces(items))

function detailOf(row: DifferenceRow): string {
  return [
    `${row.withDifference} de ${row.items} ${row.items === 1 ? 'item' : 'itens'} com diferença`,
    row.withoutCost > 0 ? `${row.withoutCost} sem custo médio` : '',
    row.recounted > 0 ? `${row.recounted} ${row.recounted === 1 ? 'recontado' : 'recontados'}` : '',
  ]
    .filter(Boolean)
    .join(' · ')
}

const lists = computed(() =>
  [
    { key: 'groups', title: 'Por grupo da contagem', rows: places.value.groups },
    { key: 'categories', title: 'Por categoria', rows: places.value.categories },
  ]
    .filter((list) => list.rows.length > 0)
    .map((list) => {
      const shown = list.rows.filter((row) => row.withDifference > 0 || row.recounted > 0)
      const max = Math.max(0, ...shown.flatMap((row) => [Number(row.shortage), Number(row.surplus)]))
      return {
        key: list.key,
        title: list.title,
        rows: shown.slice(0, REPORT_TOP).map((row) => ({
          key: row.key,
          name: row.name,
          detail: detailOf(row),
          bars: [
            { key: 'shortage', label: 'Faltas', tone: 'shortage' as const, share: barShare(row.shortage, max), text: formatSigned(`-${row.shortage}`, 'money') },
            { key: 'surplus', label: 'Sobras', tone: 'surplus' as const, share: barShare(row.surplus, max), text: formatSigned(row.surplus, 'money') },
          ],
        })),
        hidden: Math.max(shown.length - REPORT_TOP, 0),
        matched: list.rows.filter((row) => row.withDifference === 0).map((row) => row.name),
      }
    }),
)
const recountText = computed(() => {
  const { recounted, items: total } = places.value
  if (recounted === 0) return 'Nenhum item precisou ser recontado.'
  return `${recounted} de ${total} ${total === 1 ? 'item' : 'itens'} ${recounted === 1 ? 'foi recontado' : 'foram recontados'}.`
})
</script>

<template>
  <ReportBlock
    data-part="report-groups"
    title="Onde a diferença se concentra"
    subtitle="Faltas e sobras de cada parte do estoque, sem descontar uma da outra."
    :loading="loading"
    :error="error"
    @retry="$emit('retry')"
  >
    <p v-if="items.length === 0" class="text-sm text-text-muted">Nenhum item foi contado nesta contagem.</p>
    <template v-else>
      <p data-part="recounted" class="text-sm text-text-body">{{ recountText }}</p>
      <div class="grid gap-x-10 gap-y-6" :class="{ 'lg:grid-cols-2': lists.length > 1 }">
        <section v-for="list in lists" :key="list.key" :data-part="`by-${list.key}`" :aria-label="list.title" class="flex min-w-0 flex-col gap-4">
          <h3 class="text-sm font-semibold text-text">{{ list.title }}</h3>
          <ReportBars v-if="list.rows.length > 0" :rows="list.rows" />
          <p v-if="list.hidden > 0" class="text-xs text-text-muted">E mais {{ list.hidden }} com diferença menor.</p>
          <p v-if="list.matched.length > 0" data-part="places-matched" class="text-xs text-text-muted">Sem diferença: {{ list.matched.join(', ') }}.</p>
        </section>
      </div>
      <p v-if="places.inManyGroups > 0 && lists.some((list) => list.rows.length > 0)" data-part="many-groups" class="text-xs text-text-muted">
        {{ places.inManyGroups === 1 ? '1 insumo está' : `${places.inManyGroups} insumos estão` }} em mais de um grupo e {{ places.inManyGroups === 1 ? 'aparece' : 'aparecem' }} em cada um. No total da contagem, cada insumo entra uma vez só.
      </p>
    </template>
  </ReportBlock>
</template>
