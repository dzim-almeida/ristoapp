<script setup lang="ts">
// A category of the count (E02n; Stock-Count 32 §10.8): the whole card opens it, with a chip "CONTADA" or
// "FALTAM n" (no button). The labels read in the category are one line under the count.
import { ChevronRight, Tag } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseProgress } from '@/shared/components'

import type { GroupProgress } from '../types'
import { groupStatus, type LabelTotals, labelsText } from '../utils'

const { group, labels = null, highlighted = false } = defineProps<{
  group: Pick<GroupProgress, 'name' | 'total' | 'counted' | 'excluded'>
  /** The labels read in the group (E02b); null while the items load. */
  labels?: LabelTotals | null
  /** The next category to measure ("Continuar em ..."): red border (Figma 1880). */
  highlighted?: boolean
}>()

const emit = defineEmits<{ open: [] }>()

const status = computed(() => groupStatus(group))
const missing = computed(() => Math.max(group.total - group.counted - group.excluded, 0))
const chip = computed(() =>
  status.value === 'complete' ? { label: 'CONTADA', tone: 'success' as const } : { label: `FALTAM ${missing.value}`, tone: 'amber' as const },
)
</script>

<template>
  <button
    type="button"
    data-part="group-card"
    :aria-label="`${group.name}: ${chip.label.toLowerCase()}`"
    :class="[
      'flex w-full cursor-pointer flex-col gap-3 rounded-2xl border bg-surface p-5 text-left shadow-field hover:border-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none',
      highlighted ? 'border-primary' : 'border-border/90',
    ]"
    @click="emit('open')"
  >
    <span class="flex items-start justify-between gap-3">
      <span class="font-semibold text-text">{{ group.name }}</span>
      <BaseBadge data-part="group-status" :tone="chip.tone" shape="pill" size="sm" uppercase dot class="shrink-0">{{ chip.label }}</BaseBadge>
    </span>
    <span data-part="group-count" class="flex flex-wrap items-baseline gap-x-2 text-sm text-text-muted">
      <span class="text-xl font-bold text-text">{{ group.counted }} de {{ group.total }}</span> insumos
    </span>
    <BaseProgress :value="group.counted + group.excluded" :max="group.total" size="sm" :label="`Progresso de ${group.name}: ${group.counted} de ${group.total} insumos`" />
    <span class="flex items-center justify-between gap-3">
      <span v-if="labels" data-part="group-labels" class="inline-flex min-w-0 items-center gap-1.5 text-sm text-text-body">
        <Tag class="size-4 shrink-0 text-text-muted" aria-hidden="true" />{{ labelsText(labels) }}
      </span>
      <ChevronRight class="ml-auto size-5 shrink-0 text-text-muted" aria-hidden="true" />
    </span>
  </button>
</template>
