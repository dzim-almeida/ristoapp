<script setup lang="ts">
import { ChevronDown, ChevronUp, CircleCheck } from '@lucide/vue'
import { ref } from 'vue'

import { BaseButton } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { Delivery, PurchaseItem } from '../types'
import { deliveryTitle, itemsNoun, receiptQuantityText } from '../utils'

const { delivery, items, startOpen = false, showWithoutSupplier = true } = defineProps<{
  delivery: Delivery
  /** The lines whose active receipt belongs to this delivery. */
  items: PurchaseItem[]
  startOpen?: boolean
  /** Names the receipts that came without a supplier (a Pedido with a supplier). */
  showWithoutSupplier?: boolean
}>()

const open = ref(startOpen)
</script>

<template>
  <div class="rounded-xl border border-border bg-surface-subtle" data-part="delivery">
    <div class="flex flex-wrap items-center gap-3 px-4 py-3">
      <CircleCheck class="size-5 shrink-0 text-success" aria-hidden="true" />
      <div class="min-w-0 flex-1">
        <p class="font-semibold text-text" data-part="delivery-title">{{ deliveryTitle(delivery) }}</p>
        <p class="text-xs text-text-muted" data-part="delivery-meta">
          por {{ delivery.received_by_name }} ·
          {{ delivery.received_count > 0 ? `${delivery.received_count} ${itemsNoun(delivery.received_count)}` : 'recebimentos cancelados' }}
        </p>
      </div>
      <p class="text-sm font-semibold text-text tabular-nums" data-part="delivery-total">{{ formatMoney(delivery.received_total) }}</p>
      <BaseButton variant="ghost" size="sm" :trailing-icon="open ? ChevronUp : ChevronDown" :aria-expanded="open" @click="open = !open">
        {{ open ? 'Ocultar itens' : 'Ver itens' }}
      </BaseButton>
    </div>
    <div v-if="open" class="overflow-x-auto border-t border-border px-4 pb-3" data-part="delivery-items">
      <table class="w-full text-sm">
        <thead>
          <tr class="text-left text-2xs font-semibold uppercase tracking-wide text-text-muted">
            <th class="py-2 pr-3 font-semibold">Insumo</th>
            <th class="py-2 pr-3 font-semibold">Recebido</th>
            <th class="py-2 text-right font-semibold">Valor</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="line in items" :key="line.id" class="border-t border-divider" :data-key="line.id">
            <td class="py-2 pr-3">
              <p class="font-medium text-text">{{ line.item.name }}</p>
              <p class="text-xs text-text-muted">{{ line.item.sku }}</p>
              <p v-if="showWithoutSupplier && line.receipt && line.receipt.supplier === null" class="text-xs text-text-muted">Recebido sem fornecedor</p>
            </td>
            <td class="py-2 pr-3 tabular-nums text-text-body">{{ line.receipt ? receiptQuantityText(line.receipt, line.item.unit) : '—' }}</td>
            <td class="py-2 text-right font-medium text-text tabular-nums">{{ line.receipt ? formatMoney(line.receipt.total_value) : '—' }}</td>
          </tr>
          <tr v-if="items.length === 0">
            <td colspan="3" class="py-3 text-sm text-text-muted">Nenhum insumo ativo nesta entrega.</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
