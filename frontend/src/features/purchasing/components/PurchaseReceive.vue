<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, ref, toRef } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseAlert, BaseButton, BaseConfirmDialog } from '@/shared/components'

import { useDeliveryDraft } from '../composables/useDeliveryDraft'
import { useLeaveGuard } from '../composables/useLeaveGuard'
import { useReceiveDelivery } from '../composables/useReceiveDelivery'
import { PURCHASES_LIST_ROUTE_NAME } from '../route'
import type { Purchase, SupplierOrder } from '../types'
import { formatDateTime, orderKey, orderLines, receiveProgress, sortOrders } from '../utils'
import ConfirmDeliveryDialog from './ConfirmDeliveryDialog.vue'
import PurchaseStatusBadge from './PurchaseStatusBadge.vue'
import ReceiveSummaryCard from './ReceiveSummaryCard.vue'
import SupplierOrderCard from './SupplierOrderCard.vue'

const { purchase } = defineProps<{ purchase: Purchase }>()

const emit = defineEmits<{ notice: [message: string, tone?: 'success' | 'danger'] }>()

const phone = useMediaQuery('(max-width: 639px)')
const draft = useDeliveryDraft()
const guard = useLeaveGuard(() => draft.isDirty.value)
const receive = useReceiveDelivery(toRef(() => purchase.id), (message, tone) => emit('notice', message, tone))

const progress = computed(() => receiveProgress(purchase))
const orders = computed(() => sortOrders(purchase.orders))
const placedLine = computed(() => {
  const when = purchase.placed_at ? ` · Feita em ${formatDateTime(purchase.placed_at)}` : ''
  const by = purchase.placed_by_name ? ` por ${purchase.placed_by_name}` : ''
  return `${purchase.code}${when}${by}`
})

// --- confirmations -----------------------------------------------------------------------------
const modalOpen = ref(false)
const discardOpen = ref(false)
const pendingOrder = ref<SupplierOrder | null>(null) // the Pedido to open after discarding this record
const leaveOpen = computed({
  get: () => guard.confirmOpen.value,
  set: (open) => {
    if (!open) guard.stay()
  },
})

function startRecording(order: SupplierOrder): void {
  receive.clearFeedback()
  draft.openFor(order, orderLines(purchase, order).pending)
}

function onReceive(order: SupplierOrder): void {
  if (draft.isDirty.value && draft.activeKey.value !== orderKey(order)) {
    pendingOrder.value = order
    discardOpen.value = true
    return
  }
  startRecording(order)
}

function onCancel(): void {
  if (draft.isDirty.value) {
    pendingOrder.value = null
    discardOpen.value = true
  } else draft.close()
}

function discardRecord(): void {
  const next = pendingOrder.value
  pendingOrder.value = null
  draft.close()
  receive.clearFeedback()
  if (next) startRecording(next)
}

async function confirm(when: { date: string; time: string }): Promise<void> {
  const order = draft.order.value
  if (!order) return
  const ok = await receive.submit({ order, items: draft.items.value, lines: draft.lines.value, when, withoutSupplier: draft.withoutSupplier.value })
  if (ok) {
    modalOpen.value = false
    draft.close()
  } else if (!receive.keepModalOpen.value) {
    modalOpen.value = false
    // The purchase is no longer waiting for deliveries (or is gone): nothing left to record
    if (receive.feedback.value?.notPlaced || receive.feedback.value?.notFound) draft.close()
  }
}

function updateLine(index: number, patch: Partial<(typeof draft.lines.value)[number]>): void {
  Object.assign(draft.lines.value[index]!, patch)
}

async function reload(): Promise<void> {
  await receive.reload()
  draft.close()
}
</script>

<template>
  <section aria-labelledby="purchase-title" class="mx-auto flex max-w-5xl flex-col gap-6 pb-4">
    <header class="flex flex-col gap-1 border-b border-border/80 pb-5">
      <div class="pb-3">
        <RouterLink v-slot="{ navigate }" :to="{ name: PURCHASES_LIST_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Compras</BaseButton>
        </RouterLink>
      </div>
      <div class="flex flex-wrap items-center gap-3">
        <h1 id="purchase-title" class="min-w-0 text-2xl font-bold tracking-tight text-text">{{ purchase.name }}</h1>
        <PurchaseStatusBadge :purchase="purchase" />
      </div>
      <p class="text-sm text-text-muted" data-part="subtitle">{{ placedLine }}</p>
    </header>

    <BaseAlert v-if="receive.feedback.value?.modal && !modalOpen" tone="danger" live>{{ receive.feedback.value.modal }}</BaseAlert>

    <ReceiveSummaryCard
      :received="progress.received"
      :total="progress.total"
      :pending="progress.pending"
      :orders-to-receive="progress.ordersToReceive"
      :estimated-total="purchase.estimated_total"
      :received-total="purchase.received_total"
    />

    <SupplierOrderCard
      v-for="order in orders"
      :key="orderKey(order)"
      :purchase="purchase"
      :order="order"
      :recording="draft.activeKey.value === orderKey(order)"
      :blocked="draft.activeKey.value !== null && draft.activeKey.value !== orderKey(order)"
      :lines="draft.lines.value"
      :feedback="receive.feedback.value"
      :without-supplier="draft.withoutSupplier.value"
      :phone="phone"
      @receive="onReceive(order)"
      @update-line="updateLine"
      @update:without-supplier="draft.withoutSupplier.value = $event"
      @register="modalOpen = true"
      @cancel="onCancel"
      @reload="reload"
    />

    <!-- Purchasing 09 puts the action bar here -->

    <ConfirmDeliveryDialog
      v-if="draft.order.value"
      v-model:open="modalOpen"
      :order="draft.order.value"
      :items="draft.items.value"
      :lines="draft.lines.value"
      :without-supplier="draft.withoutSupplier.value"
      :submitting="receive.submitting.value"
      :error="receive.feedback.value?.modal ?? null"
      :when-error="receive.feedback.value?.when ?? null"
      @confirm="confirm"
    />

    <BaseConfirmDialog
      v-model:open="discardOpen"
      title="Descartar o registro desta entrega?"
      confirm-label="Descartar registro"
      cancel-label="Continuar registrando"
      tone="neutral"
      @confirm="discardRecord"
    >
      <p>O que foi digitado nesta entrega será perdido.</p>
    </BaseConfirmDialog>

    <BaseConfirmDialog
      v-model:open="leaveOpen"
      title="Sair sem registrar a entrega?"
      confirm-label="Sair sem registrar"
      cancel-label="Continuar registrando"
      tone="neutral"
      @confirm="guard.leave"
    >
      <p>A entrega deste fornecedor ainda não foi registrada. Se sair agora, o que foi digitado será perdido.</p>
    </BaseConfirmDialog>
  </section>
</template>
