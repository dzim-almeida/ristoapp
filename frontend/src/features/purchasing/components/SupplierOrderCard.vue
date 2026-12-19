<script setup lang="ts">
import { Box, ChevronDown, ChevronUp, CircleCheck, Package, Phone, Truck, User } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseAlert, BaseBadge, BaseButton, BaseCard, BaseIconTile } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'
import { formatPhone } from '@/shared/utils/phone'

import { NO_SUPPLIER_ORDER_HINT } from '../constants'
import type { DeliveryFeedback, DeliveryLineValues, Purchase, SupplierOrder } from '../types'
import { deliveredText, deliveryLines, itemQuantityText, itemsNoun, orderLines, pendingBadge, pendingNote } from '../utils'
import DeliveryLinesEditor from './DeliveryLinesEditor.vue'
import DeliveryStrip from './DeliveryStrip.vue'

const { purchase, order, recording = false, blocked = false, lines = [], feedback = null, withoutSupplier = false, phone = false } = defineProps<{
  purchase: Purchase
  order: SupplierOrder
  /** This Pedido is the one being received. */
  recording?: boolean
  /** Another Pedido is being received: "Receber entrega" waits (D4). */
  blocked?: boolean
  lines?: DeliveryLineValues[]
  feedback?: DeliveryFeedback | null
  withoutSupplier?: boolean
  phone?: boolean
}>()

const emit = defineEmits<{
  receive: []
  updateLine: [index: number, patch: Partial<DeliveryLineValues>]
  'update:withoutSupplier': [value: boolean]
  register: []
  cancel: []
  reload: []
}>()

const parts = computed(() => orderLines(purchase, order))
const compact = computed(() => order.pending_count === 0)
const name = computed(() => order.supplier?.name ?? 'Sem fornecedor')
const vendor = computed(() => order.supplier?.primary_vendor ?? null)
const receivedCount = computed(() => order.deliveries.reduce((sum, each) => sum + each.received_count, 0))
const open = ref(false)
const canReceive = computed(() => purchase.status === 'placed' && order.pending_count > 0)
</script>

<template>
  <!-- Delivered (or cancelled): a compact card at the end -->
  <BaseCard v-if="compact" :data-order="order.supplier?.id ?? 'none'" data-part="order-compact">
    <div class="flex flex-wrap items-center gap-3">
      <CircleCheck v-if="order.status !== 'cancelled'" class="size-5 shrink-0 text-success" aria-hidden="true" />
      <div class="min-w-0 flex-1">
        <h2 class="truncate font-semibold text-text">{{ name }}</h2>
        <p class="text-xs text-text-muted" data-part="delivered-text">{{ order.status === 'cancelled' ? 'Pedido cancelado' : deliveredText(order) }}</p>
      </div>
      <template v-if="order.status !== 'cancelled'">
        <p class="text-sm font-semibold text-text tabular-nums" data-part="order-total">{{ formatMoney(order.received_total) }}</p>
        <p class="text-xs text-text-muted" data-part="order-count">{{ receivedCount }} {{ itemsNoun(receivedCount) }}</p>
        <BaseButton variant="ghost" size="sm" :trailing-icon="open ? ChevronUp : ChevronDown" :aria-expanded="open" @click="open = !open">
          {{ open ? 'Ocultar itens' : 'Ver itens' }}
        </BaseButton>
      </template>
    </div>
    <div v-if="open" class="mt-3 flex flex-col gap-2">
      <DeliveryStrip
        v-for="delivery in order.deliveries"
        :key="delivery.id"
        :delivery="delivery"
        :items="deliveryLines(purchase, delivery)"
        :show-without-supplier="order.supplier !== null"
        start-open
      />
    </div>
  </BaseCard>

  <!-- With something pending -->
  <BaseCard v-else :data-order="order.supplier?.id ?? 'none'" data-part="order-full">
    <div class="flex flex-col gap-4">
      <div class="flex flex-wrap items-center gap-3" :class="phone ? 'flex-col items-stretch' : ''">
        <BaseIconTile :icon="order.supplier ? Truck : Box" :tone="order.supplier ? 'brand' : 'neutral'" />
        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-2">
            <h2 class="truncate text-base font-semibold text-text">{{ name }}</h2>
            <BaseBadge v-if="order.supplier && !order.supplier.is_active" tone="neutral">Fornecedor inativo</BaseBadge>
          </div>
          <p v-if="order.supplier === null" class="text-xs text-text-muted" data-part="hint">{{ NO_SUPPLIER_ORDER_HINT }}</p>
          <p v-else-if="vendor" class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-text-muted" data-part="vendor">
            <span class="inline-flex items-center gap-1"><User class="size-3.5" aria-hidden="true" />{{ vendor.name }}</span>
            <span class="inline-flex items-center gap-1"><Phone class="size-3.5" aria-hidden="true" />{{ formatPhone(vendor.phone) }}</span>
          </p>
        </div>
        <p v-if="recording" class="text-sm font-medium text-text-body" data-part="recording">Registrando entrega</p>
        <BaseButton
          v-else-if="canReceive"
          :variant="order.supplier ? 'primary' : 'secondary'"
          size="sm"
          :class="phone ? 'w-full' : ''"
          :leading-icon="Package"
          :disabled="blocked"
          @click="emit('receive')"
        >
          Receber entrega
        </BaseButton>
      </div>

      <BaseAlert v-if="recording && feedback?.card" tone="danger" live>
        <div class="flex flex-wrap items-center gap-3">
          <span>{{ feedback.card }}</span>
          <BaseButton v-if="feedback.mismatch" variant="secondary" size="sm" @click="emit('reload')">Recarregar compra</BaseButton>
        </div>
      </BaseAlert>

      <DeliveryStrip
        v-for="delivery in order.deliveries"
        :key="delivery.id"
        :delivery="delivery"
        :items="deliveryLines(purchase, delivery)"
        :show-without-supplier="order.supplier !== null"
      />

      <DeliveryLinesEditor
        v-if="recording"
        :order="order"
        :items="parts.pending"
        :lines="lines"
        :errors="feedback?.lines ?? {}"
        :supplier-problem="feedback?.supplierProblem ?? null"
        :problem-item-id="feedback?.problemItemId ?? null"
        :without-supplier="withoutSupplier"
        :phone="phone"
        @update="(index, patch) => emit('updateLine', index, patch)"
        @update:without-supplier="emit('update:withoutSupplier', $event)"
        @register="emit('register')"
        @cancel="emit('cancel')"
      />
      <ul v-else class="flex flex-col divide-y divide-divider" aria-label="Insumos pendentes">
        <li v-for="line in parts.pending" :key="line.id" class="py-3" :data-key="line.id">
          <div class="grid items-center gap-2" :class="phone ? 'grid-cols-1' : 'grid-cols-[minmax(0,2fr)_1fr_1fr_auto]'">
            <div class="min-w-0">
              <p class="truncate font-semibold text-text">{{ line.item.name }}</p>
              <p class="truncate text-xs" :class="line.missed_delivery ? 'text-amber' : 'text-text-muted'" data-part="pending-note">{{ pendingNote(line) }}</p>
            </div>
            <p class="text-sm text-text tabular-nums" data-part="pending-quantity">{{ itemQuantityText(line) }}</p>
            <p class="text-sm text-text-body tabular-nums" data-part="pending-estimate">{{ line.estimated_total === null ? 'sem preço' : formatMoney(line.estimated_total) }}</p>
            <BaseBadge :tone="pendingBadge(line).tone" data-part="pending-badge">{{ pendingBadge(line).label }}</BaseBadge>
          </div>
        </li>
      </ul>
    </div>
  </BaseCard>
</template>
