<script setup lang="ts">
import { Box, Info, ScanLine } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import { BaseBadge, BaseButton, BaseTable, type TableColumn } from '@/shared/components'
import { addDecimal, compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { UNIT_LABELS, USE_FIRST_MAX } from '../constants'
import { LOT_ROUTE_NAME } from '../route'
import type { Order, OrderItem } from '../types'
import { dayMonth, formatQuantity } from '../utils'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const {
  order,
  showValues,
  movementsLink = null,
  canRead = false,
} = defineProps<{
  order: Order
  /** "Custo da ficha" of the closed lines: admin and stockist (decision 26). */
  showValues: boolean
  /** "Ver lançamentos" (admin and stockist, decision 37); null hides it. */
  movementsLink?: RouteLocationRaw | null
  /** "Ler etiquetas" of a pending order: the app with the reading host (D2). */
  canRead?: boolean
}>()

// The page opens the reading through the bridge (Production 21 D1)
const emit = defineEmits<{ read: [] }>()

const mode = computed<'pending' | 'closed' | 'released'>(() => {
  if (order.status === 'pending') return 'pending'
  return order.cancel_kind === 'unused' ? 'released' : 'closed'
})

const columns = computed<TableColumn[]>(() => {
  const item: TableColumn = { key: 'item', label: 'Insumo' }
  if (mode.value === 'pending') {
    return [
      item,
      { key: 'required', label: 'Quantidade da receita', align: 'end' },
      { key: 'useFirst', label: 'Usar primeiro' },
      { key: 'read', label: 'Etiquetas lidas', align: 'end' },
    ]
  }
  if (mode.value === 'released') return [item, { key: 'required', label: 'Quantidade da receita', align: 'end' }]
  return [
    item,
    { key: 'required', label: 'Estimado da ficha', align: 'end' },
    { key: 'readClosed', label: 'Lido na OP', align: 'end' },
    ...(showValues ? ([{ key: 'value', label: 'Custo da ficha', align: 'end' }] satisfies TableColumn[]) : []),
  ]
})

const semi = (row: OrderItem) => row.item.kind === 'semi_prepared'

const NOTHING_READ = 'Nenhuma ainda'

/** "2 porções · 1 kg" from the readings still out of the item; "Nenhuma ainda" without any. */
function readText(row: OrderItem): string {
  const uses = order.label_uses.filter(
    (use) => use.lot.item_name === row.item.name && compareDecimal(use.remaining_quantity, '0') > 0,
  )
  if (uses.length === 0 || row.read_quantity === null || compareDecimal(row.read_quantity, '0') <= 0) return NOTHING_READ
  const noun = uses.length === 1 ? 'porção' : 'porções'
  return `${uses.length} ${noun} · ${formatQuantity(row.read_quantity, row.item.unit)}`
}

/** What the semi-prepared item took from lots in the order, net of what came back. */
function consumedText(row: OrderItem): string | null {
  const fromLots = row.consumed_lots.filter((line) => line.lot)
  if (fromLots.length === 0) return null
  const total = fromLots.reduce((sum, line) => addDecimal(sum, line.quantity, 3), '0')
  return formatQuantity(total, row.item.unit)
}

const count = computed(() => (order.items.length === 1 ? '1 insumo desta produção' : `${order.items.length} insumos desta produção`))
const unitCost = (row: OrderItem) =>
  row.posted_unit_cost == null ? null : `R$ ${formatDecimal(row.posted_unit_cost, { minPlaces: 2, maxPlaces: 4 })} / ${UNIT_LABELS[row.item.unit]}`
</script>

<template>
  <!-- "Insumos da receita" (C02 pending, C09 and C10 completed): no balance, no reservation (88) -->
  <section data-part="items" aria-labelledby="items-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <header class="flex flex-wrap items-start gap-3">
      <span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary text-white">
        <Box class="size-5" aria-hidden="true" />
      </span>
      <div class="min-w-0 flex-1">
        <h2 id="items-title" class="text-base font-semibold text-text">Insumos da receita</h2>
        <p class="text-xs text-text-muted">{{ count }}</p>
      </div>
      <BaseButton v-if="mode === 'pending' && canRead" variant="secondary" size="sm" :leading-icon="ScanLine" @click="emit('read')">
        Ler etiquetas
      </BaseButton>
    </header>

    <div class="mt-5 overflow-hidden rounded-xl border border-border">
      <div class="[&>div]:rounded-none [&>div]:border-0">
        <BaseTable :columns="columns" :rows="order.items" :row-key="(row: OrderItem) => row.item.id" caption="Insumos da receita">
          <template #cell-item="{ row }">
            <span class="flex flex-wrap items-center gap-1.5">
              <span class="font-semibold text-text">{{ row.item.name }}</span>
              <BaseBadge v-if="semi(row)" tone="violet" shape="pill">Semi-preparado</BaseBadge>
              <BaseBadge v-if="!row.item.is_active" shape="pill">Inativo</BaseBadge>
            </span>
            <!-- The lots the semi-prepared item came from, net of what came back (V3) -->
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
          <template #cell-useFirst="{ row }">
            <ul v-if="semi(row) && row.use_first.length > 0" data-part="use-first" class="flex flex-col gap-0.5 text-xs">
              <li v-for="lot in row.use_first.slice(0, USE_FIRST_MAX)" :key="lot.id" class="whitespace-nowrap">
                <span class="font-mono font-bold text-primary">{{ lot.code }}</span>
                <span class="text-text-muted"> vence {{ dayMonth(lot.expires_at) }}</span>
              </li>
            </ul>
            <span v-else-if="semi(row)" data-part="use-first" class="text-xs text-amber">Nenhum lote válido</span>
            <span v-else class="text-text-muted">—</span>
          </template>
          <template #cell-read="{ row }">
            <!-- Green once read, amber while nothing was read (C02) -->
            <span
              v-if="semi(row)"
              data-part="read"
              :class="['whitespace-nowrap font-medium tabular-nums', readText(row) === NOTHING_READ ? 'text-amber' : 'text-success-text']"
              >{{ readText(row) }}</span
            >
            <span v-else data-part="read" class="text-text-muted">—</span>
          </template>
          <template #cell-readClosed="{ row }">
            <template v-if="semi(row)">
              <span v-if="consumedText(row)" data-part="read" class="whitespace-nowrap text-text tabular-nums">{{ consumedText(row) }}</span>
              <span v-else data-part="read" class="text-xs font-semibold text-amber">Origem não informada</span>
            </template>
            <span v-else data-part="read" class="text-text-muted">—</span>
          </template>
          <template #cell-value="{ row }">
            <template v-if="row.posted_total_value != null">
              <span data-part="value" class="block font-semibold whitespace-nowrap text-text tabular-nums">{{ formatMoney(row.posted_total_value) }}</span>
              <span v-if="unitCost(row)" class="block text-xs whitespace-nowrap text-text-muted tabular-nums">{{ unitCost(row) }}</span>
            </template>
            <span v-else data-part="value" class="text-xs text-text-muted">Sem custo</span>
          </template>
        </BaseTable>
      </div>

      <footer data-part="items-footer" class="flex flex-wrap items-center justify-between gap-3 border-t border-divider bg-surface-muted/60 px-4 py-3 text-xs">
        <p v-if="mode === 'pending'" data-part="no-reservation" class="flex items-center gap-2 text-text-body">
          <Info class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
          A produção não reserva nem baixa nada. O bruto só sai do estoque na contagem; o semi-preparado sai na leitura da etiqueta.
        </p>
        <p v-else-if="mode === 'released'" class="flex items-center gap-2 text-text-body">
          <Info class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
          Nenhum insumo saiu do estoque.
        </p>
        <template v-else>
          <p class="text-text-body">Quantidades da ficha. O semi-preparado saiu do estoque na leitura da etiqueta.</p>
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
