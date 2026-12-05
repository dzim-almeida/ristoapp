<script setup lang="ts">
import { ArrowLeft, Check, X } from '@lucide/vue'
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter, type RouteLocationRaw } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'
import { isLabelReadingAvailable, requestLabelReading } from '@/shared/composables/useLabelReading'

import AdminReturnDialog from '../components/AdminReturnDialog.vue'
import CancelOrderDialog from '../components/CancelOrderDialog.vue'
import CompleteOrderDialog from '../components/CompleteOrderDialog.vue'
import LabelsPreviewDialog from '../components/LabelsPreviewDialog.vue'
import OrderCancellationInfo from '../components/OrderCancellationInfo.vue'
import OrderCostCard from '../components/OrderCostCard.vue'
import OrderHeader from '../components/OrderHeader.vue'
import OrderItemsTable from '../components/OrderItemsTable.vue'
import OrderLabelUses from '../components/OrderLabelUses.vue'
import OperatorCard from '../components/OperatorCard.vue'
import OrderLotCard from '../components/OrderLotCard.vue'
import OrderShelfLifeCard from '../components/OrderShelfLifeCard.vue'
import OrderRecipeCard from '../components/OrderRecipeCard.vue'
import OrderYieldCard from '../components/OrderYieldCard.vue'
import { useCloseOrder, type CloseFeedback, type CloseResult } from '../composables/useCloseOrder'
import { returnFeedback, useLabelReturn } from '../composables/useLabelReturn'
import { useOrder } from '../composables/useOrder'
import { MOVEMENTS_ROUTE_NAME, NOTICE_MS } from '../constants'
import { PRODUCTION_OVERVIEW_ROUTE_NAME } from '../route'
import type { CancellationPayload, CompletionPayload, LabelUse, OperatorIdentity } from '../types'
import { formatQuantity } from '../utils'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName, device } = useProductionApi()
const props = defineProps<{ orderId: string }>()

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
// R$ and the movements page: admin and stockist (decisions 26 and 37)
// Never on the device: it reads no user session there (operational decision 34)
const canSeeValues = computed(() => !device && auth.hasRole('admin', 'stockist'))

const { order, loading, notFound, error, refetch } = useOrder(computed(() => props.orderId))
const closing = useCloseOrder()

const completeOpen = ref(false)
const cancelOpen = ref(false)
const feedback = ref<CloseFeedback | null>(null)
const notice = ref<{ text: string; tone: 'success' | 'neutral' } | null>(null)
let noticeTimer: ReturnType<typeof setTimeout> | undefined
onBeforeUnmount(() => clearTimeout(noticeTimer))

function announce(text: string, tone: 'success' | 'neutral'): void {
  clearTimeout(noticeTimer)
  notice.value = { text, tone }
  noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS)
}

const pending = computed(() => order.value?.status === 'pending')
// The reading through the bridge (D1): the app's host, or the device's since Operational 10
const canRead = computed(() => isLabelReadingAvailable())

async function readLabels(): Promise<void> {
  const current = order.value
  if (!current) return
  const answer = await requestLabelReading({ order: { id: current.id, code: current.code, responsibleName: current.responsible_name } })
  if (answer.status === 'closed' && answer.changed) void refetch()
}

// --- "Devolver" a reading (C05 to C07), the admin past the limit with a password (D06) ------------
const labelReturn = useLabelReturn()
const returnBusy = ref(false)
const returnError = ref<string | null>(null)
const adminReturn = ref<LabelUse | null>(null)
const adminOpen = ref(false)
const adminPasswordError = ref<string | null>(null)
const adminError = ref<string | null>(null)

async function giveBack(use: LabelUse): Promise<void> {
  returnError.value = null
  if (use.needs_password) {
    adminReturn.value = use
    adminPasswordError.value = null
    adminError.value = null
    adminOpen.value = true
    return
  }
  returnBusy.value = true
  const result = await labelReturn.returnUse(use)
  returnBusy.value = false
  if (!result.ok) returnError.value = result.error.message
}

async function giveBackAsAdmin(auth: { password: string; justification: string }): Promise<void> {
  const use = adminReturn.value
  if (!use) return
  adminPasswordError.value = null
  adminError.value = null
  returnBusy.value = true
  const result = await labelReturn.returnUse(use, auth)
  returnBusy.value = false
  if (result.ok) {
    adminOpen.value = false
    announce('Leitura devolvida ao estoque.', 'success')
    return
  }
  const refused = returnFeedback(result.error)
  adminPasswordError.value = refused.password
  adminError.value = refused.alert
}

function openComplete(): void {
  feedback.value = null
  returnError.value = null
  completeOpen.value = true
}
function openCancel(): void {
  feedback.value = null
  returnError.value = null
  cancelOpen.value = true
}

// "Concluir" and "Cancelar" of the list menu arrive as ?acao= (Production 04 D3): the dialog opens
// on a pending order and the parameter leaves the URL
watch(
  [order, () => route.query.acao],
  ([current, action]) => {
    if (!current || (action !== 'concluir' && action !== 'cancelar')) return
    if (current.status === 'pending') {
      if (action === 'concluir') openComplete()
      else openCancel()
    }
    const query = { ...route.query }
    delete query.acao
    void router.replace({ query })
  },
  { immediate: true },
)

async function handle(result: CloseResult, dialog: typeof completeOpen): Promise<void> {
  if ('notice' in result) {
    dialog.value = false
    announce(result.notice, 'success')
    return
  }
  const { feedback: refused } = result
  if (refused.closeWith) {
    dialog.value = false
    announce(refused.closeWith, 'neutral')
    void refetch()
    return
  }
  if (refused.notFound) {
    dialog.value = false
    void refetch()
    return
  }
  feedback.value = refused
}

// On the device, with who confirmed with the PIN (Production 19); never in the app
async function complete(payload: CompletionPayload, operator?: OperatorIdentity): Promise<void> {
  feedback.value = null
  const result = await closing.complete(props.orderId, payload, operator)
  await handle(result, completeOpen)
  // The labels preview opens on the new lot (D3, frame 537-2)
  if ('closed' in result && result.closed?.lot && order.value) {
    const lot = result.closed.lot
    labelsPreview.value = {
      lotId: lot.id,
      // Who completed prints the labels of the lot on the device (decision 50)
      operator: operator ? { operator_id: operator.operator_id } : undefined,
      message: `Produção concluída. O lote ${lot.code} entrou no estoque com ${formatQuantity(result.closed.actual_quantity ?? lot.balance ?? '0', order.value.unit)}.`,
    }
    labelsOpen.value = true
  }
}

const labelsOpen = ref(false)
const labelsPreview = ref<{ lotId: string; message: string; operator?: OperatorIdentity } | null>(null)

async function cancel(payload: CancellationPayload, operator?: OperatorIdentity): Promise<void> {
  feedback.value = null
  await handle(await closing.cancel(props.orderId, payload, operator), cancelOpen)
}

/** Movements of the order: the search by its code on the day it closed (D3). */
const movementsLink = computed<RouteLocationRaw | null>(() => {
  const current = order.value
  if (!canSeeValues.value || !current?.closed_at || current.cancel_kind === 'unused') return null
  const closed = new Date(current.closed_at)
  const pad = (value: number) => String(value).padStart(2, '0')
  const day = `${closed.getFullYear()}-${pad(closed.getMonth() + 1)}-${pad(closed.getDate())}`
  return { name: MOVEMENTS_ROUTE_NAME, query: { busca: current.code, periodo: 'personalizado', de: day, ate: day } }
})
</script>

<template>
  <section aria-labelledby="order-title" class="flex flex-col gap-6">
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: routeName(PRODUCTION_OVERVIEW_ROUTE_NAME) }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Produções</BaseButton>
      </RouterLink>
    </div>

    <div v-if="loading" data-part="loading" class="flex flex-col gap-4" aria-busy="true">
      <BaseSkeleton class="h-9 w-80" />
      <BaseSkeleton class="h-32 w-full" />
      <BaseSkeleton class="h-64 w-full" />
    </div>

    <BaseEmptyState v-else-if="notFound" title="Ordem de produção não encontrada." description="Ela pode ter sido de outra empresa ou o endereço está errado." as="h1">
      <template #actions>
        <RouterLink v-slot="{ navigate }" :to="{ name: routeName(PRODUCTION_OVERVIEW_ROUTE_NAME) }" custom>
          <BaseButton @click="navigate">Voltar para Produções</BaseButton>
        </RouterLink>
      </template>
    </BaseEmptyState>

    <BaseAlert v-else-if="error" tone="danger" live>
      <div class="flex flex-wrap items-center justify-between gap-3">
        <span>Não foi possível carregar a ordem de produção.</span>
        <BaseButton variant="secondary" size="sm" @click="refetch">Tentar de novo</BaseButton>
      </div>
    </BaseAlert>

    <template v-else-if="order">
      <OrderHeader :order="order" />

      <BaseAlert v-if="notice" :tone="notice.tone" live>{{ notice.text }}</BaseAlert>

      <div class="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
        <OrderYieldCard :order="order" />
        <OrderRecipeCard :order="order" />
        <OrderShelfLifeCard :shelf-lives="order.shelf_lives" />
      </div>

      <OrderLotCard v-if="order.lot" :lot="order.lot" :unit="order.output_item.unit" />

      <!-- One "Responsável" (operational decision 48): who closed it, or who opened it while pending -->
      <OperatorCard
        :name="order.responsible_name"
        description="Quem encerrou a ordem, ou quem abriu enquanto ela está pendente"
      />

      <OrderCostCard v-if="canSeeValues && !pending && order.cancel_kind !== 'unused'" :order="order" />
      <OrderCancellationInfo v-if="order.status === 'cancelled'" :order="order" />

      <OrderItemsTable :order="order" :show-values="canSeeValues" :movements-link="movementsLink" :can-read="canRead" @read="readLabels" />

      <OrderLabelUses v-if="order.status !== 'cancelled' || order.label_uses.length > 0" :order="order" :can-return="!device" @return="giveBack" />

      <!-- Only on a pending order, as the Figma (480:868): the red outline of "Cancelar" overrides the
           secondary variant -->
      <footer v-if="pending" class="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
        <BaseButton
          variant="secondary"
          :leading-icon="X"
          class="border-danger-border! text-danger-text! hover:bg-danger-soft!"
          @click="openCancel"
        >
          Cancelar produção
        </BaseButton>
        <!-- Never blocked by stock: the order reserves and checks nothing (count decision 88) -->
        <BaseButton :leading-icon="Check" @click="openComplete">Concluir produção</BaseButton>
      </footer>

      <CompleteOrderDialog
        v-model:open="completeOpen"
        :order="order"
        :busy="closing.isPending.value"
        :feedback="feedback"
        :can-read="canRead"
        :return-busy="returnBusy"
        :return-error="returnError"
        @confirm="complete"
        @return="giveBack"
        @read="readLabels"
      />
      <LabelsPreviewDialog v-if="labelsPreview" v-model:open="labelsOpen" :lot-id="labelsPreview.lotId" :message="labelsPreview.message" :operator="labelsPreview.operator" />
      <CancelOrderDialog
        v-model:open="cancelOpen"
        :order="order"
        :busy="closing.isPending.value"
        :feedback="feedback"
        :return-busy="returnBusy"
        :return-error="returnError"
        @confirm="cancel"
        @return="giveBack"
      />
      <AdminReturnDialog
        v-model:open="adminOpen"
        :use="adminReturn"
        :busy="returnBusy"
        :password-error="adminPasswordError"
        :error="adminError"
        @confirm="giveBackAsAdmin"
      />
    </template>
  </section>
</template>
