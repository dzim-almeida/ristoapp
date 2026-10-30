<script setup lang="ts">
import { Box, CircleCheck, Info, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import { BaseBadge, BaseTable, type TableColumn } from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { Order, OrderItem } from '../types'
import { formatQuantity } from '../utils'
import StockStatusBadge from './StockStatusBadge.vue'

const { order, showValues, movementsLink = null } = defineProps<{
  order: Order
  /** "Valor" of the posted lines: admin and stockist (decision 26). */
  showValues: boolean
  /** "Ver lançamentos" (admin and stockist, decision 37); null hides it. */
  movementsLink?: RouteLocationRaw | null
}>()

const mode = computed<'pending' | 'posted' | 'released'>(() => {
  if (order.status === 'pending') return 'pending'
  return order.cancel_kind === 'unused' ? 'released' : 'posted'
})

const columns = computed<TableColumn[]>(() => {
  const item: TableColumn = { key: 'item', label: 'Insumo' }
  if (mode.value === 'pending') {
    return [
      item,
      { key: 'required', label: 'Qtd. necessária', align: 'end' },
      { key: 'balance', label: 'Saldo em estoque', align: 'end' },
      { key: 'status', label: 'Status estoque', align: 'end' },
    ]
  }
  if (mode.value === 'released') return [item, { key: 'required', label: 'Qtd. reservada', align: 'end' }]
  return [
    item,
    { key: 'required', label: 'Qtd. baixada', align: 'end' },
    ...(showValues ? ([{ key: 'value', label: 'Valor', align: 'end' }] satisfies TableColumn[]) : []),
  ]
})

const short = computed(() => order.items.filter((row) => row.status !== null && row.status !== 'available').length)
const count = computed(() => (order.items.length === 1 ? '1 insumo desta produção' : `${order.items.length} insumos desta produção`))
const unitCost = (row: OrderItem) =>
  row.posted_unit_cost === null ? null : `R$ ${formatDecimal(row.posted_unit_cost, { minPlaces: 2, maxPlaces: 4 })} / ${UNIT_LABELS[row.item.unit]}`
</script>

<template>
  <!-- "Insumos da produção" of the Figma (480:868), in the three statuses (decision 34) -->
  <section data-part="items" aria-labelledby="items-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <header class="flex items-start gap-3">
      <span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary text-white">
        <Box class="size-5" aria-hidden="true" />
      </span>
      <div>
        <h2 id="items-title" class="text-base font-semibold text-text">Insumos da produção</h2>
        <p class="text-xs text-text-muted">{{ count }}</p>
      </div>
    </header>

    <div class="mt-5 overflow-hidden rounded-xl border border-border">
      <div class="[&>div]:rounded-none [&>div]:border-0">
        <BaseTable :columns="columns" :rows="order.items" :row-key="(row: OrderItem) => row.item.id" caption="Insumos da produção">
          <template #cell-item="{ row }">
            <span class="flex flex-wrap items-center gap-1.5">
              <span class="font-semibold text-text">{{ row.item.name }}</span>
              <BaseBadge v-if="row.item.kind === 'semi_prepared'" tone="violet" shape="pill">Semi-preparado</BaseBadge>
              <BaseBadge v-if="!row.item.is_active" shape="pill">Inativo</BaseBadge>
            </span>
          </template>
          <template #cell-required="{ row }">
            <span class="font-semibold whitespace-nowrap text-text tabular-nums">{{ formatQuantity(row.required_quantity, row.item.unit) }}</span>
          </template>
          <template #cell-balance="{ row }">
            <span
              data-part="balance"
              :class="['whitespace-nowrap tabular-nums', row.status === 'available' ? 'text-text-body' : 'font-semibold text-danger-text']"
            >
              {{ row.balance_quantity === null ? '—' : formatQuantity(row.balance_quantity, row.item.unit) }}
            </span>
          </template>
          <template #cell-status="{ row }">
            <StockStatusBadge v-if="row.status" :status="row.status" />
          </template>
          <template #cell-value="{ row }">
            <span data-part="value" class="block font-semibold whitespace-nowrap text-text tabular-nums">{{ formatMoney(row.posted_total_value) }}</span>
            <span v-if="unitCost(row)" class="block text-xs whitespace-nowrap text-text-muted tabular-nums">{{ unitCost(row) }}</span>
          </template>
        </BaseTable>
      </div>

      <footer data-part="items-footer" class="flex flex-wrap items-center justify-between gap-3 border-t border-divider bg-surface-muted/60 px-4 py-3 text-xs">
        <template v-if="mode === 'pending' && short === 0">
          <p class="flex items-center gap-2 text-text-body">
            <CircleCheck class="size-4 shrink-0 text-success-text" aria-hidden="true" />
            Todos os insumos têm saldo suficiente para esta produção.
          </p>
          <strong class="font-bold tracking-wider text-success-text uppercase">Estoque OK</strong>
        </template>
        <template v-else-if="mode === 'pending'">
          <p class="flex items-center gap-2 text-text-body">
            <TriangleAlert class="size-4 shrink-0 text-danger-text" aria-hidden="true" />
            {{ short === 1 ? 'Há 1 insumo com saldo insuficiente ou parcial' : `Há ${short} insumos com saldo insuficiente ou parcial` }}
            para esta produção.
          </p>
          <strong class="font-bold tracking-wider text-danger-text uppercase">Atenção necessária</strong>
        </template>
        <p v-else-if="mode === 'released'" class="flex items-center gap-2 text-text-body">
          <Info class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
          A reserva foi liberada. Nenhum insumo foi baixado.
        </p>
        <template v-else>
          <p class="text-text-body">Quantidades baixadas do estoque no fechamento da ordem.</p>
          <RouterLink
            v-if="movementsLink"
            data-part="movements-link"
            :to="movementsLink"
            class="font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >
            Ver lançamentos
          </RouterLink>
        </template>
      </footer>
    </div>
  </section>
</template>
