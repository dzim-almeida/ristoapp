<script setup lang="ts">
import { Ellipsis, Eye, Tag, Undo2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAvatar, BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton, BaseTable, type TableColumn } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { useProductionApi } from '../composables/useProductionApi'
import { orderLabelUses } from '../composables/useOrderLabelUses'
import { LOT_ROUTE_NAME } from '../route'
import type { LabelUse, Order } from '../types'
import { formatQuantity, hourMinute } from '../utils'

const { order, canReturn = false } = defineProps<{
  order: Order
  /** "Devolver" on a pending order: the app (the device returns through Operational 10). */
  canReturn?: boolean
}>()

// The page gives the reading back (frontend rule §2)
const emit = defineEmits<{ return: [use: LabelUse] }>()

const { routeName } = useProductionApi()
const pending = computed(() => order.status === 'pending')
const caption = computed(() => orderLabelUses(order).caption)
const columns = computed<TableColumn[]>(() => [
  { key: 'label', label: 'Etiqueta' },
  { key: 'quantity', label: 'Quantidade', align: 'end' },
  { key: 'actor', label: 'Quem leu' },
  { key: 'time', label: 'Hora', align: 'end' },
  ...(pending.value && canReturn ? ([{ key: 'actions', label: 'Ações', align: 'end' }] satisfies TableColumn[]) : []),
])

const returned = (use: LabelUse) => compareDecimal(use.remaining_quantity, '0') <= 0
/** "devolvida por Ana às 14:30": the last return of a reading given back in full. */
function returnedText(use: LabelUse): string | null {
  const last = [...use.returns].reverse().find((entry) => entry.kind === 'return')
  return returned(use) && last ? `devolvida por ${last.actor_name} às ${hourMinute(last.created_at)}` : null
}
</script>

<template>
  <!-- "Etiquetas lidas nesta OP" (C02, C09): each reading already left the stock (94) -->
  <section data-part="order-label-uses" aria-labelledby="label-uses-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <header class="flex items-start gap-3">
      <span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary text-white">
        <Tag class="size-5" aria-hidden="true" />
      </span>
      <div class="min-w-0 flex-1">
        <h2 id="label-uses-title" class="text-base font-semibold text-text">Etiquetas lidas nesta OP</h2>
        <p data-part="label-uses-caption" class="text-xs text-text-muted">{{ caption }}</p>
      </div>
    </header>

    <p v-if="order.label_uses.length === 0" data-part="no-label-uses" class="mt-4 text-sm text-text-muted">Nenhuma etiqueta lida ainda.</p>
    <div v-else class="mt-5 overflow-hidden rounded-xl border border-border [&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="columns" :rows="order.label_uses" :row-key="(use: LabelUse) => use.id" caption="Etiquetas lidas nesta OP">
        <template #cell-label="{ row }">
          <span data-part="label-use" :class="['flex flex-col', returned(row) ? 'text-text-muted line-through' : '']">
            <span class="font-semibold">{{ row.lot.item_name }} · {{ row.portion_label }}</span>
            <span class="font-mono text-xs">{{ row.lot.code }}</span>
          </span>
          <span v-if="returnedText(row)" data-part="returned" class="block text-xs text-text-muted">{{ returnedText(row) }}</span>
        </template>
        <template #cell-quantity="{ row }">
          <span :class="['whitespace-nowrap tabular-nums', returned(row) ? 'text-text-muted line-through' : 'text-text']">
            {{ formatQuantity(row.quantity, row.unit) }}
          </span>
        </template>
        <template #cell-actor="{ row }">
          <span class="flex items-center gap-2 whitespace-nowrap text-text">
            <BaseAvatar :name="row.actor_name" size="sm" />{{ row.actor_name }}
          </span>
        </template>
        <template #cell-time="{ row }">
          <span class="tabular-nums">{{ hourMinute(row.used_at) }}</span>
        </template>
        <template #cell-actions="{ row }">
          <!-- The three dots of the tables (C02, D10): see the lot, give the reading back -->
          <div class="flex justify-end">
            <BaseDropdownMenu align="end" width="md">
              <template #trigger>
                <BaseIconButton :icon="Ellipsis" :label="`Ações para ${row.lot.item_name} · ${row.portion_label}`" />
              </template>
              <BaseDropdownMenuItem :icon="Eye" :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: row.lot.id } }">Ver lote</BaseDropdownMenuItem>
              <BaseDropdownMenuItem v-if="row.can_return && !returned(row)" :icon="Undo2" @select="emit('return', row)">Devolver</BaseDropdownMenuItem>
            </BaseDropdownMenu>
          </div>
        </template>
      </BaseTable>
    </div>
  </section>
</template>
