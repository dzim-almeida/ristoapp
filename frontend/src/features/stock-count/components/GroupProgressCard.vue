<script setup lang="ts">
import { Tag } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseProgress } from '@/shared/components'

import { GROUP_STATUS_BADGES } from '../constants'
import type { GroupProgress } from '../types'
import { groupStatus, type LabelTotals, labelsText } from '../utils'

const { group, canMeasure, labels = null } = defineProps<{
  group: Pick<GroupProgress, 'name' | 'total' | 'counted' | 'excluded'>
  /** false once the execution takes no more measurements: "Ver" instead of "Continuar". */
  canMeasure: boolean
  /** The labels read in the group (E02b); null while the items load. */
  labels?: LabelTotals | null
}>()

const emit = defineEmits<{ open: [] }>()

const status = computed(() => groupStatus(group))
const badge = computed(() => GROUP_STATUS_BADGES[status.value])
/** A complete group is revised; one still open is continued (E02b). */
const action = computed(() => {
  if (!canMeasure) return { label: 'Ver', variant: 'secondary' as const }
  return status.value === 'complete' ? { label: 'Revisar', variant: 'secondary' as const } : { label: 'Continuar', variant: 'primary' as const }
})
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
</script>

<template>
  <article data-part="group-card" :aria-label="group.name" class="flex flex-col gap-3 rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
    <div class="flex items-start justify-between gap-3">
      <h3 class="font-semibold text-text">{{ group.name }}</h3>
      <BaseBadge data-part="group-status" :tone="badge.tone" shape="pill" size="sm" uppercase dot class="shrink-0">{{ badge.label }}</BaseBadge>
    </div>
    <p class="flex flex-wrap items-baseline gap-x-2 text-sm text-text-muted">
      <span data-part="group-count"><span class="text-xl font-bold text-text">{{ group.counted }} de {{ group.total }}</span> insumos</span>
      <span v-if="group.excluded > 0" data-part="group-excluded">· {{ plural(group.excluded, 'excluído', 'excluídos') }}</span>
    </p>
    <BaseProgress :value="group.counted + group.excluded" :max="group.total" size="sm" :label="`Progresso de ${group.name}: ${group.counted} de ${group.total} insumos`" />
    <div class="flex items-center justify-between gap-3">
      <p v-if="labels" data-part="group-labels" class="inline-flex min-w-0 items-center gap-1.5 text-sm text-text-body">
        <Tag class="size-4 shrink-0 text-text-muted" aria-hidden="true" />{{ labelsText(labels) }}
      </p>
      <BaseButton :variant="action.variant" class="ml-auto" @click="emit('open')">{{ action.label }}</BaseButton>
    </div>
  </article>
</template>
