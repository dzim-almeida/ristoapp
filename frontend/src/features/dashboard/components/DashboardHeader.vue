<script setup lang="ts">
// Header of the dashboard (Dashboard 07 §7.1, frame D1): title, the position of the moment and the cycles
import { CalendarDays } from '@lucide/vue'

import { BaseBadge, BaseSkeleton } from '@/shared/components'

import type { Context } from '../types'
import { cyclesPillLabel, formatCycleRange, formatPosition } from '../utils'

const props = defineProps<{ context?: Context; status: 'pending' | 'error' | 'ready' }>()

const lastCycle = (context: Context) => context.cycles[0]
</script>

<template>
  <header class="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
    <div class="flex flex-col gap-1">
      <h1 class="text-2xl font-bold text-text">Visão Geral da Empresa</h1>
      <p class="text-sm text-text-muted">Custos, estoque, produção e vendas do restaurante.</p>
    </div>

    <div class="flex flex-col items-start gap-2 md:items-end">
      <div class="flex flex-wrap gap-2">
        <template v-if="status === 'pending'">
          <BaseSkeleton shape="block" width="w-52" height="h-9" />
          <BaseSkeleton shape="block" width="w-36" height="h-9" />
        </template>
        <template v-else-if="props.context">
          <BaseBadge tone="neutral" size="md" :icon="CalendarDays">
            Posição de {{ formatPosition(props.context.generated_at) }}
          </BaseBadge>
          <BaseBadge tone="neutral" size="md">{{ cyclesPillLabel(props.context.cycles.length) }}</BaseBadge>
        </template>
      </div>

      <p v-if="status === 'pending'" class="text-sm">
        <BaseSkeleton shape="line" width="w-64" />
      </p>
      <p v-else-if="status === 'error'" class="text-sm text-danger-text">Não foi possível carregar o último ciclo.</p>
      <p v-else-if="props.context" class="text-sm text-text-muted">
        <template v-if="lastCycle(props.context)">
          Último ciclo fechado: {{ formatCycleRange(lastCycle(props.context).start_day, lastCycle(props.context).end_day) }}
        </template>
        <template v-else>Sem ciclo fechado</template>
      </p>
    </div>
  </header>
</template>
