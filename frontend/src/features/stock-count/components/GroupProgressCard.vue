<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseProgress } from '@/shared/components'

import { GROUP_STATUS_BADGES } from '../constants'
import type { GroupProgress } from '../types'
import { groupStatus } from '../utils'

const { group, canMeasure } = defineProps<{
  group: Pick<GroupProgress, 'name' | 'total' | 'counted' | 'excluded'>
  /** false once the execution takes no more measurements: "Ver" instead of "Continuar". */
  canMeasure: boolean
}>()

const emit = defineEmits<{ open: [] }>()

const badge = computed(() => GROUP_STATUS_BADGES[groupStatus(group)])
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
</script>

<template>
  <article data-part="group-card" :aria-label="group.name" class="flex flex-col gap-3 rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
    <BaseBadge data-part="group-status" :tone="badge.tone" shape="pill" size="sm" uppercase dot class="self-start">{{ badge.label }}</BaseBadge>
    <h3 class="font-semibold text-text">{{ group.name }}</h3>
    <p class="flex flex-wrap items-baseline gap-x-2 text-sm text-text-muted">
      <span data-part="group-count"><span class="text-xl font-bold text-text">{{ group.counted }} de {{ group.total }}</span> insumos</span>
      <span v-if="group.excluded > 0" data-part="group-excluded">· {{ plural(group.excluded, 'excluído', 'excluídos') }}</span>
    </p>
    <BaseProgress :value="group.counted + group.excluded" :max="group.total" size="sm" :label="`Progresso de ${group.name}: ${group.counted} de ${group.total} insumos`" />
    <BaseButton :variant="canMeasure ? 'primary' : 'secondary'" class="w-full" @click="emit('open')">{{ canMeasure ? 'Continuar' : 'Ver' }}</BaseButton>
  </article>
</template>
