<script setup lang="ts">
import { ChevronDown, Eye, EyeOff } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseAvatar, BaseBadge, BaseProgress } from '@/shared/components'

import { FREQUENCY_LABELS, MODALITY_LABELS } from '../constants'
import type { Execution, Routine } from '../types'
import { formatTime, scheduleText, weekdayDay } from '../utils'
import StatusBadge from './StatusBadge.vue'

const { routine, execution } = defineProps<{
  routine: Routine
  /** The open execution of the routine (GET /executions/{id}), for its progress. */
  execution: Execution | null
}>()

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`

// The band: the open execution, or the date that can be started (overdue or today)
const band = computed(() => {
  const open = routine.open_execution
  if (open) {
    const day = execution?.scheduled_for ?? routine.startable_date
    return {
      code: open.code,
      status: open.status,
      day: day ? `${weekdayDay(day)} · ${formatTime(routine.scheduled_time)}` : '—',
      progress: execution?.progress ?? null,
    }
  }
  if (routine.status === 'paused' || !routine.startable_date) return null
  return { code: null, status: null, day: `${weekdayDay(routine.startable_date)} · ${formatTime(routine.scheduled_time)}`, progress: null }
})
const overdue = computed(() => routine.overdue_date !== null && routine.overdue_date === routine.startable_date)

const percent = computed(() => {
  const progress = band.value?.progress
  if (!progress) return 0
  const countable = progress.total - progress.excluded
  return countable > 0 ? Math.round((progress.counted / countable) * 100) : 0
})
const progressText = computed(() => {
  const progress = band.value?.progress
  return progress ? `${progress.counted} de ${plural(progress.total - progress.excluded, 'insumo', 'insumos')} · ${percent.value}%` : ''
})

const recurrence = computed(() => `${FREQUENCY_LABELS[routine.frequency]} · ${scheduleText(routine)}`)
const activeGroups = computed(() => routine.groups.filter((group) => group.is_active).length)
const showGroups = ref(false)
</script>

<template>
  <div class="flex flex-col gap-4">
    <div
      v-if="band"
      data-part="occurrence"
      class="grid grid-cols-1 gap-4 rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:grid-cols-2 lg:grid-cols-[auto_auto_1fr] lg:gap-8"
    >
      <div class="flex flex-col gap-1">
        <p class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ band.code ? 'Ocorrência atual' : 'Próxima ocorrência' }}</p>
        <p class="flex flex-wrap items-center gap-2">
          <span v-if="band.code" data-part="code" class="font-mono text-lg font-bold text-text">{{ band.code }}</span>
          <StatusBadge v-if="band.status" kind="execution" :status="band.status" />
          <BaseBadge v-else-if="overdue" tone="danger" shape="pill" size="sm" uppercase dot>Atrasada</BaseBadge>
          <BaseBadge v-else tone="neutral" shape="pill" size="sm" uppercase dot>Programada</BaseBadge>
        </p>
      </div>
      <div class="flex flex-col gap-1">
        <p class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Prevista para</p>
        <p data-part="day" class="text-base font-semibold text-text">{{ band.day }}</p>
      </div>
      <div v-if="band.progress" class="flex flex-col gap-2 sm:col-span-2 lg:col-span-1">
        <p class="flex items-center justify-between gap-3 text-2xs font-semibold tracking-wide text-text-muted uppercase">
          <span>Progresso</span>
          <span data-part="progress" class="text-sm font-semibold tracking-normal text-text normal-case">{{ progressText }}</span>
        </p>
        <BaseProgress :value="percent" :label="`Progresso da contagem ${band.code}: ${progressText}`" />
      </div>
    </div>

    <dl data-part="config" class="grid grid-cols-1 divide-divider rounded-2xl border border-border/90 bg-surface shadow-field sm:grid-cols-2 lg:grid-cols-4 lg:divide-x">
      <div class="flex flex-col gap-1 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Recorrência</dt>
        <dd data-part="recurrence" class="font-semibold text-text">{{ recurrence }}</dd>
        <dd v-if="routine.next_date && routine.status === 'active'" data-part="next" class="text-xs text-text-muted">
          Próxima: {{ weekdayDay(routine.next_date) }}
        </dd>
      </div>
      <div class="flex flex-col gap-1 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Responsável</dt>
        <dd class="flex items-center gap-2 font-semibold text-text">
          <BaseAvatar :name="routine.default_responsible.name" size="sm" />
          <span data-part="responsible">{{ routine.default_responsible.name }}</span>
        </dd>
      </div>
      <div class="flex flex-col gap-1 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Modalidade</dt>
        <dd data-part="modality" class="flex items-center gap-2 font-semibold text-text">
          <component :is="routine.modality === 'blind' ? EyeOff : Eye" class="size-4" aria-hidden="true" />
          {{ MODALITY_LABELS[routine.modality] }}
        </dd>
      </div>
      <div class="flex flex-col gap-1 p-5">
        <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">O que conta</dt>
        <!-- Every item (Stock-Count 26 §6.3): the total of today, no group list -->
        <template v-if="routine.all_items">
          <dd data-part="groups" class="font-semibold text-text">Todos os insumos · {{ routine.unique_item_count }} hoje</dd>
          <dd data-part="all-items-caption" class="text-xs text-text-muted">ativos e inativos com saldo</dd>
        </template>
        <dd v-if="!routine.all_items" data-part="groups" class="font-semibold text-text">
          {{ plural(activeGroups, 'grupo', 'grupos') }} · {{ plural(routine.unique_item_count, 'insumo', 'insumos') }}
        </dd>
        <dd v-if="!routine.all_items">
          <button
            type="button"
            class="inline-flex items-center gap-1 text-sm font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            :aria-expanded="showGroups"
            aria-controls="routine-group-list"
            @click="showGroups = !showGroups"
          >
            {{ showGroups ? 'Ocultar grupos' : 'Ver grupos' }}
            <ChevronDown :class="['size-4 transition-transform', showGroups && 'rotate-180']" aria-hidden="true" />
          </button>
          <ul v-show="showGroups" id="routine-group-list" class="mt-2 flex flex-col gap-1 text-sm text-text-body">
            <li v-for="group in routine.groups" :key="group.id" class="flex items-center gap-2">
              {{ group.name }}
              <BaseBadge v-if="!group.is_active" tone="neutral" shape="pill" size="sm">Inativo</BaseBadge>
            </li>
          </ul>
        </dd>
      </div>
    </dl>
  </div>
</template>
