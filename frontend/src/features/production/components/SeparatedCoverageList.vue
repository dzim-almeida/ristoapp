<script setup lang="ts">
import { Check, CircleAlert, ScanLine } from '@lucide/vue'

import { BaseButton } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { shortDateTime } from '../labels'
import type { OrderItem, SeparatePreset } from '../types'
import { formatQuantity } from '../utils'

const { items } = defineProps<{
  /** The semi-prepared items of the order. */
  items: OrderItem[]
}>()

const emit = defineEmits<{ separate: [preset: SeparatePreset] }>()

const missing = (row: OrderItem) => row.missing_quantity !== null && compareDecimal(row.missing_quantity, '0') > 0
const show = (row: OrderItem, value: string | null) => formatQuantity(value ?? '0', row.item.unit)
const coverage = (row: OrderItem) =>
  `${show(row, row.separated_quantity)} de ${show(row, row.required_quantity)}${missing(row) ? ` · falta separar ${show(row, row.missing_quantity)}` : ''}`
</script>

<template>
  <!-- Preview "Cobertura do Separado" (V3): the lot and the portion the PVPS will consume -->
  <section aria-labelledby="coverage-title" class="flex flex-col gap-2">
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <h3 id="coverage-title" class="text-xs font-semibold tracking-wider text-text-body uppercase">Semi-preparados separados</h3>
      <span class="text-xs text-text-muted">A ordem consome o separado que vence primeiro</span>
    </div>
    <ul class="divide-y divide-divider overflow-hidden rounded-xl border border-border">
      <li
        v-for="row in items"
        :key="row.item.id"
        data-part="coverage-item"
        :class="['flex flex-wrap items-center gap-3 px-4 py-3', missing(row) && 'bg-amber-soft']"
      >
        <span
          :class="['flex size-7 shrink-0 items-center justify-center rounded-full', missing(row) ? 'bg-surface text-amber' : 'bg-success-soft text-success']"
          aria-hidden="true"
        >
          <CircleAlert v-if="missing(row)" class="size-4" />
          <Check v-else class="size-4" />
        </span>
        <div class="min-w-0 flex-1">
          <p class="text-sm">
            <strong class="font-semibold text-text">{{ row.item.name }}</strong>{{ ' ' }}
            <span :class="missing(row) ? 'text-amber' : 'text-text-muted'">{{ coverage(row) }}</span>
          </p>
          <p v-for="(planned, index) in row.planned_lots" :key="planned.lot?.id ?? `none-${index}`" class="text-xs text-text-muted">
            <template v-if="planned.lot">
              <span class="font-mono font-bold text-primary">{{ planned.lot.code }}</span>
              · {{ planned.portions_label ?? show(row, planned.quantity) }} · vence {{ shortDateTime(planned.lot.expires_at) }}
            </template>
            <template v-else>Sem lote · {{ show(row, planned.quantity) }}</template>
          </p>
          <p v-if="missing(row) && row.suggested_lot" class="text-xs text-text-muted">
            Sugestão: <span class="font-mono font-bold text-primary">{{ row.suggested_lot.code }}</span> · vence
            {{ shortDateTime(row.suggested_lot.expires_at) }}
          </p>
        </div>
        <BaseButton
          v-if="missing(row)"
          variant="secondary"
          size="sm"
          :leading-icon="ScanLine"
          @click="emit('separate', { itemId: row.item.id, suggestedLotCode: row.suggested_lot?.code ?? null })"
        >
          Ler ou digitar
        </BaseButton>
      </li>
    </ul>
  </section>
</template>
