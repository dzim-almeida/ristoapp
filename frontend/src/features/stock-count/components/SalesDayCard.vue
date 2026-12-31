<script setup lang="ts">
// The last day of sales of a closing in its result (Stock-Count 61 §8.3): shown, or asked for while the CMV %
// waits for it (sales decision 209).
import { CalendarCheck, TriangleAlert } from '@lucide/vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import type { SalesDay } from '../schemas/execution-detail.schema'
import { salesDayLabel } from '../utils'

const { salesDay } = defineProps<{ salesDay: SalesDay }>()
const emit = defineEmits<{ edit: [] }>()
</script>

<template>
  <div v-if="salesDay.confirmed" data-part="sales-day-card" class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
    <div class="flex min-w-0 items-center gap-3">
      <CalendarCheck class="size-5 shrink-0 text-text-muted" aria-hidden="true" />
      <p class="flex flex-col">
        <span class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Último dia de vendas incluído</span>
        <span data-part="sales-day-value" class="font-semibold text-text">{{ salesDayLabel(salesDay.confirmed) }}</span>
      </p>
    </div>
    <BaseButton variant="secondary" size="sm" @click="emit('edit')">Corrigir</BaseButton>
  </div>
  <BaseAlert v-else data-part="sales-day-card" tone="warning" :icon="TriangleAlert" title="Dia de vendas não confirmado">
    O CMV % deste ciclo e do próximo não aparece até você confirmar.
    <template #actions>
      <BaseButton variant="secondary" size="sm" @click="emit('edit')">Confirmar dia</BaseButton>
    </template>
  </BaseAlert>
</template>
