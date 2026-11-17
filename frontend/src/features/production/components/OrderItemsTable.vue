<script setup lang="ts">
import { Box, CircleCheck, Info, ScanLine, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import { BaseAlert, BaseBadge, BaseButton, BaseTable, type TableColumn } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import { LOT_ROUTE_NAME } from '../route'
import { shortDateTime } from '../labels'
import type { Order, OrderItem, SeparatePreset } from '../types'
import { formatQuantity, joinLabels } from '../utils'
import StockStatusBadge from './StockStatusBadge.vue'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const { order, showValues, movementsLink = null } = defineProps<{
  order: Order
  /** "Valor" of the posted lines: admin and stockist (decision 26). */
  showValues: boolean
  /** "Ver lançamentos" (admin and stockist, decision 37); null hides it. */
  movementsLink?: RouteLocationRaw | null
}>()

// "Ler ou digitar código" opens the separate dialog of Production 09 (D2)
const emit = defineEmits<{ separate: [preset: SeparatePreset] }>()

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
      ...(hasSemiPrepared.value ? ([{ key: 'separated', label: 'Separado', align: 'end' }] satisfies TableColumn[]) : []),
      { key: 'status', label: hasSemiPrepared.value ? 'Status' : 'Status estoque', align: 'end' },
    ]
  }
  if (mode.value === 'released') return [item, { key: 'required', label: 'Qtd. reservada', align: 'end' }]
  return [
    item,
    { key: 'required', label: 'Qtd. baixada', align: 'end' },
    ...(showValues ? ([{ key: 'value', label: 'Valor', align: 'end' }] satisfies TableColumn[]) : []),
  ]
})

const semiPrepared = computed(() => order.items.filter((row) => row.item.kind === 'semi_prepared'))
const hasSemiPrepared = computed(() => semiPrepared.value.length > 0)
const missing = (row: OrderItem) => row.missing_quantity !== null && compareDecimal(row.missing_quantity, '0') > 0
/** Pending semi-prepared items still short of separated (decision 59). */
const toSeparate = computed(() => (mode.value === 'pending' ? semiPrepared.value.filter(missing) : []))
const suggestions = computed(() => toSeparate.value.filter((row) => row.suggested_lot))
const firstPreset = computed<SeparatePreset | null>(() => {
  const row = toSeparate.value[0]
  return row ? { itemId: row.item.id, suggestedLotCode: row.suggested_lot?.code ?? null } : null
})
const pendingNote = computed(() =>
  joinLabels(toSeparate.value.map((row) => `${formatQuantity(row.missing_quantity!, row.item.unit)} de ${row.item.name}`)),
)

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
      <div class="min-w-0 flex-1">
        <h2 id="items-title" class="text-base font-semibold text-text">Insumos da produção</h2>
        <p class="text-xs text-text-muted">{{ count }}</p>
      </div>
      <BaseButton v-if="mode === 'pending' && hasSemiPrepared" variant="secondary" size="sm" :leading-icon="ScanLine" @click="emit('separate', firstPreset ?? { itemId: semiPrepared[0]!.item.id, suggestedLotCode: null })">
        Ler ou digitar código
      </BaseButton>
    </header>

    <BaseAlert v-if="suggestions.length > 0" data-part="separation-hint" :icon="Info" class="mt-4">
      <strong>Separe os semi-preparados antes de concluir.</strong> Leia o QR da etiqueta ou digite o código do lote. Sugestão pela
      validade:
      <template v-for="(row, index) in suggestions" :key="row.item.id">
        <strong>{{ row.item.name }}</strong> <span class="font-mono font-bold text-primary">{{ row.suggested_lot!.code }}</span
        >{{ index < suggestions.length - 2 ? ', ' : index === suggestions.length - 2 ? ' e ' : '.' }}
      </template>
    </BaseAlert>

    <div class="mt-5 overflow-hidden rounded-xl border border-border">
      <div class="[&>div]:rounded-none [&>div]:border-0">
        <BaseTable :columns="columns" :rows="order.items" :row-key="(row: OrderItem) => row.item.id" caption="Insumos da produção">
          <template #cell-item="{ row }">
            <span class="flex flex-wrap items-center gap-1.5">
              <span class="font-semibold text-text">{{ row.item.name }}</span>
              <BaseBadge v-if="row.item.kind === 'semi_prepared'" tone="violet" shape="pill">Semi-preparado</BaseBadge>
              <BaseBadge v-if="!row.item.is_active" shape="pill">Inativo</BaseBadge>
            </span>
            <!-- What the PVPS will use (pending) or used (completed) of a semi-prepared item (V3) -->
            <p v-if="mode === 'pending' && row.planned_lots[0]?.lot" class="mt-0.5 text-xs text-text-muted">
              Use primeiro: <span class="font-mono font-bold text-primary">{{ row.planned_lots[0].lot.code }}</span> · vence
              {{ shortDateTime(row.planned_lots[0].lot.expires_at) }}
            </p>
            <p v-else-if="mode === 'pending' && row.suggested_lot" class="mt-0.5 text-xs text-text-muted">
              Leia primeiro: <span class="font-mono font-bold text-primary">{{ row.suggested_lot.code }}</span> · vence
              {{ shortDateTime(row.suggested_lot.expires_at) }}
            </p>
            <ul v-if="mode !== 'pending' && row.consumed_lots.length > 0" data-part="consumed-lots" class="mt-0.5 text-xs text-text-muted">
              <li v-for="(used, index) in row.consumed_lots" :key="used.lot?.id ?? `none-${index}`">
                <template v-if="used.lot">
                  <RouterLink
                    :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: used.lot.id } }"
                    class="font-mono font-bold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                  >{{ used.lot.code }}</RouterLink
                  > · {{ formatQuantity(used.quantity, row.item.unit) }}
                </template>
                <template v-else>Sem lote · {{ formatQuantity(used.quantity, row.item.unit) }}</template>
              </li>
            </ul>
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
          <template #cell-separated="{ row }">
            <span
              v-if="row.item.kind === 'semi_prepared'"
              data-part="separated"
              :class="['font-semibold whitespace-nowrap tabular-nums', missing(row) ? 'text-amber' : 'text-success-text']"
            >
              {{ formatQuantity(row.separated_quantity ?? '0', row.item.unit) }}
            </span>
            <span v-else class="text-text-muted">—</span>
          </template>
          <template #cell-status="{ row }">
            <!-- A semi-prepared item is ready when separated (decision 59) -->
            <template v-if="row.item.kind === 'semi_prepared' && row.missing_quantity !== null">
              <BaseBadge v-if="missing(row)" data-part="separation-status" tone="amber" shape="pill" uppercase class="font-bold whitespace-nowrap">
                Falta separar {{ formatQuantity(row.missing_quantity, row.item.unit) }}
              </BaseBadge>
              <BaseBadge v-else data-part="separation-status" tone="success" shape="pill" uppercase class="font-bold">Separado</BaseBadge>
            </template>
            <StockStatusBadge v-else-if="row.status" :status="row.status" />
          </template>
          <template #cell-value="{ row }">
            <span data-part="value" class="block font-semibold whitespace-nowrap text-text tabular-nums">{{ formatMoney(row.posted_total_value) }}</span>
            <span v-if="unitCost(row)" class="block text-xs whitespace-nowrap text-text-muted tabular-nums">{{ unitCost(row) }}</span>
          </template>
        </BaseTable>
      </div>

      <footer data-part="items-footer" class="flex flex-wrap items-center justify-between gap-3 border-t border-divider bg-surface-muted/60 px-4 py-3 text-xs">
        <template v-if="toSeparate.length > 0">
          <p class="flex items-center gap-2 text-text-body">
            <TriangleAlert class="size-4 shrink-0 text-amber" aria-hidden="true" />
            Falta separar {{ pendingNote }}. A conclusão fica bloqueada até o separado cobrir o necessário.
          </p>
          <strong data-part="separation-pending" class="font-bold tracking-wider text-amber uppercase">Separação pendente</strong>
        </template>
        <template v-else-if="mode === 'pending' && short === 0">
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
