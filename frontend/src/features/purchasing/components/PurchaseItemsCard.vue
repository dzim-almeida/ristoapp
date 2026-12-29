<script setup lang="ts">
import { Info, ShoppingCart } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseCard, BaseEmptyState, BaseSectionHeader } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { PURCHASE_ITEMS_MAX } from '../schemas/purchase.schema'
import type { DraftLine, ItemSupplier, PurchaseItemOption } from '../types'
import { BLANK_QUANTITY_TEXT } from '../constants'
import { blankQuantityCount, draftTotals } from '../utils'
import PurchaseItemSearchField from './PurchaseItemSearchField.vue'
import PurchaseLineRow from './PurchaseLineRow.vue'

const { lines, openKey = null, errors = {}, phone = false } = defineProps<{
  lines: DraftLine[]
  openKey?: string | null
  /** Errors by path: `lines.{i}.quantity`, ... */
  errors?: Record<string, string>
  phone?: boolean
}>()

const emit = defineEmits<{
  select: [option: PurchaseItemOption]
  toggle: [key: string]
  remove: [key: string]
  update: [key: string, patch: Partial<DraftLine>]
  setSupplier: [key: string, supplier: ItemSupplier | null]
}>()

const totals = computed(() => draftTotals(lines))
const blankCount = computed(() => blankQuantityCount(lines))
const atLimit = computed(() => lines.length >= PURCHASE_ITEMS_MAX)
const count = computed(() => `${lines.length} ${lines.length === 1 ? 'insumo' : 'insumos'}`)

function errorsOf(index: number): Record<string, string> {
  const prefix = `lines.${index}.`
  return Object.fromEntries(Object.entries(errors).filter(([path]) => path.startsWith(prefix)).map(([path, message]) => [path.slice(prefix.length), message]))
}
</script>

<template>
  <BaseCard class="overflow-hidden">
    <div class="flex flex-col gap-4">
      <BaseSectionHeader title="Insumos da compra" :icon="ShoppingCart">
        <template #aside><BaseBadge>{{ count }}</BaseBadge></template>
      </BaseSectionHeader>
      <PurchaseItemSearchField
        :existing-keys="lines.map((line) => line.key)"
        :disabled="atLimit"
        :disabled-hint="atLimit ? 'Limite de 100 insumos por compra.' : null"
        @select="emit('select', $event)"
      />
      <p v-if="errors.lines" class="text-sm text-danger-text" role="alert">{{ errors.lines }}</p>
    </div>

    <div class="-mx-7 mt-5 border-t border-divider">
      <div
        v-if="lines.length > 0 && !phone"
        class="grid grid-cols-[minmax(0,2.2fr)_1fr_1fr_minmax(0,1.4fr)_1fr_auto] gap-3 bg-surface-subtle px-8 py-2 text-2xs font-semibold uppercase tracking-wide text-text-muted"
        aria-hidden="true"
      >
        <span>Insumo</span><span>Estoque</span><span>Quantidade</span><span>Fornecedor</span><span class="text-right">Estimativa</span>
        <span class="w-20" />
      </div>
      <ul v-if="lines.length > 0" aria-label="Insumos da compra">
        <PurchaseLineRow
          v-for="(line, index) in lines"
          :key="line.key"
          :line="line"
          :open="openKey === line.key || Object.keys(errorsOf(index)).length > 0"
          :errors="errorsOf(index)"
          :phone="phone"
          @toggle="emit('toggle', line.key)"
          @remove="emit('remove', line.key)"
          @update="emit('update', line.key, $event)"
          @set-supplier="emit('setSupplier', line.key, $event)"
        />
      </ul>
      <BaseEmptyState
        v-else
        title="Nenhum insumo na compra"
        description="Busque um insumo acima ou inclua uma sugestão."
        as="h3"
      />
      <div class="flex flex-wrap items-center justify-between gap-3 bg-surface-subtle px-8 py-4">
        <p class="flex flex-wrap items-center gap-3 text-sm text-text-body">
          <span>{{ count }}</span>
          <span v-if="blankCount > 0" class="inline-flex items-center gap-1.5 text-amber" data-part="blank-quantity">
            <Info class="size-4" aria-hidden="true" />{{ BLANK_QUANTITY_TEXT(blankCount) }}
          </span>
          <span v-if="totals.withoutPrice > 0" class="inline-flex items-center gap-1.5 text-amber">
            <Info class="size-4" aria-hidden="true" />{{ totals.withoutPrice }} sem preço, fora do total
          </span>
        </p>
        <p class="text-sm text-text-body">
          Total estimado <span class="ml-2 text-xl font-bold text-text tabular-nums" data-part="total">{{ formatMoney(totals.total) }}</span>
        </p>
      </div>
    </div>
  </BaseCard>
</template>
