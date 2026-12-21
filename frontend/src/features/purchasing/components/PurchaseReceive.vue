<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, ref, toRef } from 'vue'
import { useQueryClient } from '@tanstack/vue-query'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { BaseAlert, BaseButton, BaseConfirmDialog, BaseSegmentedControl } from '@/shared/components'

import { useDeliveryDraft } from '../composables/useDeliveryDraft'
import { usePurchaseActions } from '../composables/usePurchaseActions'
import { useReceiptActions } from '../composables/useReceiptActions'
import { useLeaveGuard } from '../composables/useLeaveGuard'
import { useReceiveDelivery } from '../composables/useReceiveDelivery'
import { ANALYSIS_VIEW_QUERY, PURCHASE_VIEW_LEGEND, PURCHASE_VIEW_OPTIONS, purchasingKeys } from '../constants'
import { PURCHASES_LIST_ROUTE_NAME } from '../route'
import type { Purchase, PurchaseItem, SupplierOrder } from '../types'
import { canCancel, canClose, closedNotice, formatDate, formatDateTime, orderKey, orderLines, pendingLines, receiveProgress, sortOrders } from '../utils'
import CancelPurchaseDialog from './CancelPurchaseDialog.vue'
import CancelReceiptDialog from './CancelReceiptDialog.vue'
import ClosePurchaseDialog from './ClosePurchaseDialog.vue'
import ConfirmDeliveryDialog from './ConfirmDeliveryDialog.vue'
import CorrectReceiptDialog from './CorrectReceiptDialog.vue'
import PriceAnalysisPanel from './PriceAnalysisPanel.vue'
import PurchaseActionsBar from './PurchaseActionsBar.vue'
import PurchaseClosedNotice from './PurchaseClosedNotice.vue'
import PurchaseStatusBadge from './PurchaseStatusBadge.vue'
import ReceiveSummaryCard from './ReceiveSummaryCard.vue'
import SupplierOrderCard from './SupplierOrderCard.vue'

const { purchase } = defineProps<{ purchase: Purchase }>()

const emit = defineEmits<{ notice: [message: string, tone?: 'success' | 'danger'] }>()

const phone = useMediaQuery('(max-width: 639px)')
const route = useRoute()
const router = useRouter()
const queryClient = useQueryClient()
const draft = useDeliveryDraft()
const guard = useLeaveGuard(() => draft.isDirty.value)
const receive = useReceiveDelivery(toRef(() => purchase.id), (message, tone) => emit('notice', message, tone))

const purchaseId = toRef(() => purchase.id)
const purchaseActions = usePurchaseActions(purchaseId, (message, tone) => emit('notice', message, tone))
const receiptActions = useReceiptActions(purchaseId, (message, tone) => emit('notice', message, tone))

const progress = computed(() => receiveProgress(purchase))
const orders = computed(() => sortOrders(purchase.orders))
const placedLine = computed(() => {
  const when = purchase.placed_at ? ` · Feita em ${formatDateTime(purchase.placed_at)}` : ''
  const by = purchase.placed_by_name ? ` por ${purchase.placed_by_name}` : ''
  const closed =
    purchase.status === 'completed' && purchase.completed_at
      ? ` · Concluída em ${formatDate(purchase.completed_at)}`
      : purchase.status === 'cancelled' && purchase.cancelled_at
        ? ` · Cancelada em ${formatDate(purchase.cancelled_at)}`
        : ''
  return `${purchase.code}${when}${by}${closed}`
})
const notice = computed(() => closedNotice(purchase))

// --- view switch of a completed purchase (Purchasing 19 §5, D1) ---------------------------------
const switchable = computed(() => purchase.status === 'completed')
const view = computed({
  get: () => (switchable.value && route.query.vista === ANALYSIS_VIEW_QUERY ? 'analysis' : 'deliveries'),
  set: (value: string) => {
    const { vista: _previous, ...query } = route.query
    void router.replace({ query: value === 'analysis' ? { ...query, vista: ANALYSIS_VIEW_QUERY } : query })
  },
})
const showAnalysis = computed(() => view.value === 'analysis')
/** The analysis answered 409: the purchase is not completed any more (e.g. cancelled in another tab). */
function onNotCompleted(): void {
  void queryClient.invalidateQueries({ queryKey: purchasingKeys.purchase(purchase.id) })
}
/** The admin adjusts receipts of a placed or completed purchase; never a cancelled one. */
const adjustable = computed(() => purchase.status === 'placed' || purchase.status === 'completed')

// --- closing and adjusting (Purchasing 09) -----------------------------------------------------
const closeOpen = ref(false)
const cancelOpen = ref(false)
const cancelReceiptOpen = ref(false)
const correctOpen = ref(false)
const target = ref<PurchaseItem | null>(null)

function openClose(): void {
  purchaseActions.clearFeedback()
  closeOpen.value = true
}
function openCancel(): void {
  purchaseActions.clearFeedback()
  cancelOpen.value = true
}
function openCorrect(item: PurchaseItem): void {
  receiptActions.reset()
  target.value = item
  correctOpen.value = true
}
function openCancelReceipt(item: PurchaseItem): void {
  receiptActions.reset()
  target.value = item
  cancelReceiptOpen.value = true
}

async function closePurchase(reason: string): Promise<void> {
  if ((await purchaseActions.close(reason)) !== 'error') closeOpen.value = false
}
async function cancelPurchase(reason: string): Promise<void> {
  if ((await purchaseActions.cancel(reason)) !== 'error') cancelOpen.value = false
}
async function cancelReceipt(form: { reason: string; password: string }): Promise<void> {
  if (target.value && (await receiptActions.cancelReceipt(target.value, form)) !== 'error') cancelReceiptOpen.value = false
}
async function correctReceipt(form: { quantity: string; totalValue: string; withoutSupplier: boolean; reason: string; password: string }): Promise<void> {
  if (target.value && (await receiptActions.correctReceipt(target.value, form)) !== 'error') correctOpen.value = false
}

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

    <BaseSegmentedControl v-if="switchable" v-model="view" :options="[...PURCHASE_VIEW_OPTIONS]" :legend="PURCHASE_VIEW_LEGEND" tone="brand" :block="phone" class="self-start" />

    <PurchaseClosedNotice v-if="notice" :text="notice.text" />

    <PriceAnalysisPanel v-if="showAnalysis" :purchase-id="purchase.id" @not-completed="onNotCompleted" />

    <template v-else>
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
      :record-items="draft.items.value"
      :feedback="receive.feedback.value"
      :without-supplier="draft.withoutSupplier.value"
      :phone="phone"
      :adjustable="adjustable"
      @correct="openCorrect"
      @cancel-receipt="openCancelReceipt"
      @receive="onReceive(order)"
      @update-line="updateLine"
      @update:without-supplier="draft.withoutSupplier.value = $event"
      @register="modalOpen = true"
      @cancel="onCancel"
      @reload="reload"
    />

    <PurchaseActionsBar
      :can-close="canClose(purchase)"
      :cancel-visible="canCancel(purchase).visible"
      :cancel-enabled="canCancel(purchase).enabled"
      @close="openClose"
      @cancel="openCancel"
    />
    </template>

    <ClosePurchaseDialog
      v-model:open="closeOpen"
      :lines="pendingLines(purchase)"
      :submitting="purchaseActions.submitting.value === 'close'"
      :feedback="purchaseActions.feedback.value"
      @confirm="closePurchase"
    />
    <CancelPurchaseDialog
      v-model:open="cancelOpen"
      :code="purchase.code"
      :submitting="purchaseActions.submitting.value === 'cancel'"
      :feedback="purchaseActions.feedback.value"
      @confirm="cancelPurchase"
    />
    <CancelReceiptDialog
      v-model:open="cancelReceiptOpen"
      :item="target"
      :submitting="receiptActions.submitting.value === 'cancel-receipt'"
      :feedback="receiptActions.feedback.value"
      @confirm="cancelReceipt"
    />
    <CorrectReceiptDialog
      v-model:open="correctOpen"
      :item="target"
      :submitting="receiptActions.submitting.value === 'correct'"
      :feedback="receiptActions.feedback.value"
      :supplier-problem="receiptActions.supplierProblem.value"
      @confirm="correctReceipt"
    />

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
