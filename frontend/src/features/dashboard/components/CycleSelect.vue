<script setup lang="ts">
// The cycle filter of one card (Dashboard 08 §7.4, frame S7): the closed cycles of the context.
// Picking the last cycle clears the choice, so the card goes back to the last cycle.
import { ChevronDown } from '@lucide/vue'
import { computed } from 'vue'

import {
  BaseBadge,
  BaseButton,
  BaseDropdownMenu,
  BaseDropdownMenuLabel,
  BaseDropdownMenuRadioGroup,
  BaseDropdownMenuRadioItem,
} from '@/shared/components'

import type { CycleRef } from '../types'
import { formatCycleDayMonth, formatCycleShort, formatLocalDayMonth } from '../utils'

const props = defineProps<{
  cycles: CycleRef[]
  /** execution_id of the cycle the card shows */
  selected: string
  compact?: boolean
}>()
const emit = defineEmits<{ select: [executionId: string | undefined] }>()

const current = computed(() => props.cycles.find((cycle) => cycle.execution_id === props.selected) ?? props.cycles[0])

function pick(executionId: string) {
  // The first cycle is the last closed one: choosing it means "no choice"
  emit('select', executionId === props.cycles[0]?.execution_id ? undefined : executionId)
}
</script>

<template>
  <BaseDropdownMenu v-if="current" align="end" width="md">
    <template #trigger>
      <BaseButton variant="secondary" size="sm" :trailing-icon="ChevronDown" aria-haspopup="listbox">
        {{ compact ? formatCycleShort(current.start_day, current.end_day) : `Ciclo: ${formatCycleDayMonth(current.start_day, current.end_day)}` }}
      </BaseButton>
    </template>

    <BaseDropdownMenuLabel>CICLOS FECHADOS · ÚLTIMOS {{ cycles.length }} CICLOS</BaseDropdownMenuLabel>
    <BaseDropdownMenuRadioGroup label="Ciclos fechados" :model-value="current.execution_id" @update:model-value="(value) => pick(String(value))">
      <BaseDropdownMenuRadioItem v-for="(cycle, index) in cycles" :key="cycle.execution_id" :value="cycle.execution_id">
        <span class="flex w-full items-center justify-between gap-3">
          <span>{{ formatCycleDayMonth(cycle.start_day, cycle.end_day) }}</span>
          <span class="flex gap-1.5">
            <BaseBadge v-if="index === 0" tone="neutral" size="sm">Último ciclo</BaseBadge>
            <BaseBadge v-if="cycle.revised_at" tone="amber" size="sm">revisado em {{ formatLocalDayMonth(cycle.revised_at) }}</BaseBadge>
          </span>
        </span>
      </BaseDropdownMenuRadioItem>
    </BaseDropdownMenuRadioGroup>
  </BaseDropdownMenu>
</template>
