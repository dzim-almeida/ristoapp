<script setup lang="ts">
// "Maiores diferenças" (Stock-Count 67 §6.2): the ten items that miss the most and the ten that exceed the most.
import { computed } from 'vue'

import { BaseAlert } from '@/shared/components'

import type { ResultItem } from '../types'
import { barShare, differencesWithoutCost, formatSigned, hasDifference, topDifferences } from '../utils'
import ReportBars from './ReportBars.vue'
import ReportBlock from './ReportBlock.vue'

const { items, loading, error } = defineProps<{ items: ResultItem[]; loading: boolean; error: boolean }>()
defineEmits<{ retry: [] }>()

const lists = computed(() => {
  const sides = [
    { key: 'shortage' as const, title: 'Maiores faltas', empty: 'Nenhuma falta com valor.', items: topDifferences(items, 'shortage') },
    { key: 'surplus' as const, title: 'Maiores sobras', empty: 'Nenhuma sobra com valor.', items: topDifferences(items, 'surplus') },
  ]
  // One scale for both lists: a bar twice as long is twice the money, on either side
  const max = Math.max(0, ...sides.flatMap((side) => side.items.map((item) => Math.abs(Number(item.estimated_value)))))
  return sides.map((side) => ({
    ...side,
    rows: side.items.map((item) => ({
      key: item.id,
      name: item.item.name,
      detail: formatSigned(item.difference, 'quantity', item.item.unit),
      bars: [{ key: side.key, tone: side.key, share: barShare(item.estimated_value.replace(/^-/, ''), max), text: formatSigned(item.estimated_value, 'money') }],
    })),
  }))
})
const matched = computed(() => !items.some(hasDifference))
const withoutCost = computed(() => differencesWithoutCost(items))
</script>

<template>
  <ReportBlock
    data-part="report-differences"
    title="Maiores diferenças"
    :subtitle="matched ? undefined : 'Até 10 insumos de cada lado, do maior valor para o menor. Comece por eles.'"
    :loading="loading"
    :error="error"
    @retry="$emit('retry')"
  >
    <p v-if="items.length === 0" data-part="no-items" class="text-sm text-text-muted">Nenhum item foi contado nesta contagem.</p>
    <BaseAlert v-else-if="matched" data-part="all-matched" tone="success" title="Tudo bateu com o sistema">Nenhum insumo desta contagem ficou com diferença.</BaseAlert>
    <template v-else>
      <div class="grid gap-x-10 gap-y-6 lg:grid-cols-2">
        <section v-for="list in lists" :key="list.key" :data-part="`top-${list.key}`" :aria-label="list.title" class="flex min-w-0 flex-col gap-4">
          <h3 class="text-sm font-semibold text-text">{{ list.title }}</h3>
          <ReportBars v-if="list.rows.length > 0" :rows="list.rows" />
          <p v-else class="text-sm text-text-muted">{{ list.empty }}</p>
        </section>
      </div>
      <p v-if="withoutCost > 0" data-part="differences-without-cost" class="text-xs text-text-muted">
        {{ withoutCost === 1 ? '1 insumo com diferença está sem custo médio e não aparece aqui.' : `${withoutCost} insumos com diferença estão sem custo médio e não aparecem aqui.` }}
      </p>
    </template>
  </ReportBlock>
</template>
