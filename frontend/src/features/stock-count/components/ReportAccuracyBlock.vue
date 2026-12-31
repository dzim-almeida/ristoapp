<script setup lang="ts">
// "Evolução da acuracidade" (Stock-Count 67 §6.5): this count beside the ones of the same kind before it. The
// axis is fixed at 0 to 100%, so a small change never looks like a big one.
import { computed } from 'vue'

import { usePhone } from '../composables/useScreen'
import type { Execution } from '../types'
import { accuracyChange, countCompleteness, countCut, executionTitle, formatDate, percentText, shortDate, type MeasuredCount } from '../utils'
import ReportBlock from './ReportBlock.vue'

const { execution, previous, loading, error } = defineProps<{
  execution: Execution | null
  /** Oldest first. */
  previous: MeasuredCount[]
  loading: boolean
  error: boolean
}>()
defineEmits<{ retry: [] }>()

/** On a phone, more columns than this and their values touch each other. */
const PHONE_COLUMNS = 5
const phone = usePhone()

const complete = computed(() => execution !== null && countCompleteness(execution) === 'complete')
const kindText = computed(() => (complete.value ? 'completas' : 'parciais'))
const last = computed(() => previous[previous.length - 1] ?? null)

const columns = computed(() => {
  if (!execution || execution.accuracy === null) return []
  return [...previous.slice(phone.value ? 1 - PHONE_COLUMNS : 0), { ...execution, accuracy: execution.accuracy }].map((count) => ({
    id: count.id,
    current: count.id === execution.id,
    name: executionTitle(count),
    day: shortDate(countCut(count)),
    date: formatDate(countCut(count)),
    text: percentText(count.accuracy),
    height: `${Math.min(Number(count.accuracy), 100)}%`,
  }))
})
const change = computed(() => (execution?.accuracy && last.value ? accuracyChange(execution.accuracy, last.value.accuracy) : null))
</script>

<template>
  <ReportBlock
    data-part="report-accuracy"
    title="Evolução da acuracidade"
    :subtitle="`Itens que bateram com o sistema em cada contagem. Só entram contagens ${kindText}, para comparar iguais.`"
    :loading="loading"
    :error="error"
    @retry="$emit('retry')"
  >
    <p v-if="columns.length === 0" class="text-sm text-text-muted">Esta contagem não tem acuracidade: nenhum item foi contado.</p>
    <template v-else>
      <p v-if="change && last" data-part="accuracy-change" class="text-sm text-text-body">
        Esta contagem: <strong class="font-semibold text-text">{{ columns[columns.length - 1]!.text }}</strong>, {{ change }} ({{ executionTitle(last) }}).
      </p>
      <p v-else data-part="accuracy-first" class="text-sm text-text-body">
        Esta contagem: <strong class="font-semibold text-text">{{ columns[0]!.text }}</strong>. Não há contagem {{ complete ? 'completa' : 'parcial' }} anterior para comparar.
      </p>
      <ol v-if="change" class="flex h-52 max-w-2xl items-stretch gap-1 sm:gap-2">
        <li v-for="column in columns" :key="column.id" data-part="accuracy-column" :data-current="column.current || undefined" :title="`${column.name}, ${column.date}: ${column.text}`" class="flex min-w-0 flex-1 flex-col">
          <span class="sr-only">{{ column.name }}, {{ column.date }}: {{ column.text }}</span>
          <span class="flex min-h-0 flex-1 flex-col pt-5" aria-hidden="true">
            <span class="relative flex min-h-0 flex-1 items-end justify-center border-b border-border">
              <span class="relative block w-full max-w-6 rounded-t-sm" :class="column.current ? 'bg-primary' : 'bg-border-strong'" :style="{ height: column.height }">
                <span class="absolute bottom-full left-1/2 mb-1 -translate-x-1/2 text-2xs font-semibold whitespace-nowrap text-text tabular-nums sm:text-xs">{{ column.text }}</span>
              </span>
            </span>
          </span>
          <span class="flex h-6 items-end justify-center text-2xs whitespace-nowrap tabular-nums" :class="column.current ? 'font-semibold text-text' : 'text-text-muted'" aria-hidden="true">{{ column.current ? 'Esta' : column.day }}</span>
        </li>
      </ol>
      <p v-if="!complete && change" data-part="accuracy-partial-note" class="text-xs text-text-muted">Contagens parciais podem ter medido insumos diferentes. Use a comparação como referência.</p>
    </template>
  </ReportBlock>
</template>
