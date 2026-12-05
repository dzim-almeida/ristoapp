<script setup lang="ts">
import { CircleCheck } from '@lucide/vue'
import { computed } from 'vue'

import { BaseProgress } from '@/shared/components'

import type { ExecutionProgress, GroupProgress } from '../types'
import { instantTime, type LabelTotals } from '../utils'

const {
  progress,
  groups,
  lastSavedAt = null,
  bar = false,
  hideTotal = false,
  labels = null,
} = defineProps<{
  progress: ExecutionProgress
  groups: GroupProgress[]
  lastSavedAt?: string | null
  /** The total as a compact bar fixed at the top (phones, frame 20). */
  bar?: boolean
  /** The card without the total and its progress bar: the fixed bar shows them (phones). */
  hideTotal?: boolean
  /** Labels read and pots weighed in the whole count (Stock-Count 19); null while loading. */
  labels?: LabelTotals | null
}>()

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`

const detail = computed(() => {
  const parts = [`de ${plural(progress.total, 'insumo contado', 'insumos contados')}`]
  if (progress.excluded > 0) parts.push(plural(progress.excluded, 'excluído', 'excluídos'))
  return parts.join(' · ')
})
// An item in two groups counts in both: the sum of the groups passes the total by it
const shared = computed(() => Math.max(groups.reduce((sum, group) => sum + group.total, 0) - progress.total, 0))
const sharedText = computed(() =>
  shared.value === 1
    ? '1 insumo está em mais de um grupo e conta uma vez no total.'
    : `${shared.value} insumos estão em mais de um grupo e contam uma vez no total.`,
)
</script>

<template>
  <!-- Phones: the total sticks under the top bar while the groups scroll -->
  <div
    v-if="bar"
    data-part="total-bar"
    class="sticky top-16 z-10 -mx-4 flex flex-col gap-2 border-b border-border bg-surface/95 px-4 py-3 backdrop-blur"
  >
    <p class="text-sm text-text-muted">
      <span data-part="bar-counted" class="text-base font-bold text-text">{{ progress.counted }} de {{ progress.total }}</span>
      {{ progress.total === 1 ? 'insumo contado' : 'insumos contados' }}
    </p>
    <BaseProgress :value="progress.counted" :max="progress.total" size="sm" :label="`Progresso da contagem: ${progress.counted} de ${plural(progress.total, 'insumo', 'insumos')}`" />
  </div>
  <section v-else aria-labelledby="progress-title" class="flex flex-col gap-4 rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:p-6">
    <h2 id="progress-title" class="sr-only">Progresso</h2>
    <div class="flex flex-wrap items-baseline justify-between gap-3">
      <p v-if="!hideTotal" class="flex flex-wrap items-baseline gap-2">
        <span data-part="counted" class="text-4xl font-bold text-text">{{ progress.counted }}</span>
        <span data-part="detail" class="text-sm text-text-muted">{{ detail }}</span>
      </p>
      <p v-if="lastSavedAt" data-part="last-saved" class="inline-flex items-center gap-1.5 text-xs font-medium text-success-text">
        <CircleCheck class="size-3.5" aria-hidden="true" />Salvo automaticamente às {{ instantTime(lastSavedAt) }}
      </p>
    </div>
    <BaseProgress v-if="!hideTotal" :value="progress.counted" :max="progress.total" :label="`Progresso da contagem: ${progress.counted} de ${plural(progress.total, 'insumo', 'insumos')}`" />
    <ul class="flex flex-wrap gap-x-6 gap-y-1 text-sm" data-part="counters">
      <li><span class="font-bold text-text">{{ progress.counted }}</span> <span class="text-text-muted">Contados</span></li>
      <li><span class="font-bold text-amber">{{ progress.pending }}</span> <span class="text-text-muted">Pendentes</span></li>
      <template v-if="labels">
        <li data-part="labels-read"><span class="font-bold text-text">{{ labels.labels }}</span> <span class="text-text-muted">Etiquetas lidas</span></li>
        <li data-part="pots-weighed"><span class="font-bold text-text">{{ labels.pots }}</span> <span class="text-text-muted">Potes pesados</span></li>
      </template>
      <li><span class="font-bold text-text-body">{{ progress.excluded }}</span> <span class="text-text-muted">Excluídos</span></li>
    </ul>
    <p v-if="shared > 0" data-part="shared" class="text-xs text-text-muted">{{ sharedText }}</p>
  </section>
</template>
