<script setup lang="ts">
import { ArrowLeft, Check } from '@lucide/vue'
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter, type RouteLocationRaw } from 'vue-router'

import { BaseAlert, BaseButton, BaseEmptyState, BaseLink } from '@/shared/components'

import ConsumptionTable from '../components/ConsumptionTable.vue'
import MissingValueNotice from '../components/MissingValueNotice.vue'
import ReviewNotices from '../components/ReviewNotices.vue'
import ReviewSummaryCards from '../components/ReviewSummaryCards.vue'
import PostingStepper from '../components/PostingStepper.vue'
import { useConfirmPosting } from '../composables/useConfirmPosting'
import { usePostingDraftGuard } from '../composables/usePostingDraftGuard'
import { usePostingPreview, type PostingError } from '../composables/usePostingPreview'
import { MODE_QUERY, NEW_POSTING_ROUTE_NAME, PAIRING_ROUTE_NAME, POSTING_ROUTE_NAME } from '../constants'
import { usePostingDraftStore } from '../store'
import { buildPostingRequest, resaleItemIds, toConsumptionRows } from '../utils'

const FILE_STEPS = ['Envio', 'Pareamento', 'Conferência', 'Confirmação']
const MANUAL_STEPS = ['Registro', 'Conferência', 'Confirmação']

const router = useRouter()
const draft = usePostingDraftStore()
const ready = usePostingDraftGuard('any')
const manual = draft.source === 'manual'
const review = usePostingPreview()
const confirmation = useConfirmPosting()

// Taken once: the review is a forecast of this body (D1)
const body = buildPostingRequest(draft)
onMounted(() => {
  if (ready && body) void review.run(body)
})

// --- repeated periods (Sales 29 §8.2) ----------------------------------------------------------------
const sameSales = ref(false)
/** "O faturamento está certo sem eles" (Sales 32 §8.3). */
const valueConfirmed = ref(false)
// A new review starts unmarked: the admin declares only what he is seeing (D2)
watch(
  () => review.preview.value,
  () => {
    sameSales.value = false
    valueConfirmed.value = false
  },
)

function recalculate(): void {
  confirmation.clearError()
  sameSales.value = false
  valueConfirmed.value = false
  if (body) void review.run(body)
}

// --- way back ---------------------------------------------------------------------------------------
const uploadRoute: RouteLocationRaw = { name: NEW_POSTING_ROUTE_NAME, query: manual ? { [MODE_QUERY]: 'manual' } : {} }
const backRoute: RouteLocationRaw = manual ? uploadRoute : { name: PAIRING_ROUTE_NAME }
const backLabel = manual ? 'Voltar para o registro' : 'Voltar para o pareamento'

const ACTION_LABELS: Partial<Record<PostingError['action'], string>> = {
  back: 'Voltar',
  pairing: 'Voltar para o pareamento',
  upload: 'Voltar para o envio',
}
const actionLabel = (error: PostingError) => ACTION_LABELS[error.action] ?? null
const actionRoute = (error: PostingError): RouteLocationRaw =>
  error.action === 'pairing' ? { name: PAIRING_ROUTE_NAME } : error.action === 'upload' ? uploadRoute : backRoute
/** "Abrir lançamento" for FILE_ALREADY_POSTED, when the posting route exists. */
const postingLink = (error: PostingError): RouteLocationRaw | null =>
  error.action === 'open-posting' && error.postingId && router.hasRoute(POSTING_ROUTE_NAME)
    ? { name: POSTING_ROUTE_NAME, params: { postingId: error.postingId } }
    : null
const previewError = computed(() => review.error.value)
const confirmError = computed(() => confirmation.error.value)

function retryPreview(): void {
  if (body) void review.run(body)
}

// --- footer -------------------------------------------------------------------------------------------
const preview = computed(() => review.preview.value)
// The review item has no resale flag: what the pairing or the manual entry sent to an item is resale
const resaleIds = computed(() => resaleItemIds(draft))
const consumption = computed(() => (preview.value ? toConsumptionRows(preview.value.items, resaleIds.value) : []))
// The same file posted in another tab: nothing more to confirm (§10)
const alreadyPosted = computed(
  () => review.error.value?.code === 'FILE_ALREADY_POSTED' || confirmation.error.value?.code === 'FILE_ALREADY_POSTED',
)
const canConfirm = computed(() => Boolean(preview.value) && Boolean(body) && !alreadyPosted.value && !review.loading.value)

function confirm(): void {
  if (!canConfirm.value || !body) return
  // Exactly the postings listed, and only when declared (decision 217)
  const declared = sameSales.value ? (preview.value?.overlaps ?? []).map((overlap) => overlap.posting_id) : []
  // Only when marked: the box appears only with products to confirm
  const confirmed = valueConfirmed.value && (preview.value?.missing_value.count ?? 0) > 0
  void confirmation.confirm({
    ...body,
    ...(declared.length ? { overlap_confirmations: declared } : {}),
    ...(confirmed ? { value_confirmed: true as const } : {}),
  })
}
</script>

<template>
  <section aria-labelledby="review-title" class="flex flex-col gap-6">
    <div>
      <RouterLink v-slot="{ navigate }" :to="backRoute" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">{{ backLabel }}</BaseButton>
      </RouterLink>
      <h1 id="review-title" class="mt-6 text-3xl font-bold tracking-tight text-text">Conferência do Lançamento</h1>
      <p class="mt-1 text-sm text-text-muted">Confira o consumo esperado pelas fichas antes de confirmar. Confirmar não muda o estoque.</p>
    </div>
    <PostingStepper :steps="manual ? MANUAL_STEPS : FILE_STEPS" :current="manual ? 2 : 3" />

    <!-- A draft without a period computes nothing: say so instead of a blank page -->
    <BaseEmptyState v-if="ready && !body" title="Informe o período das vendas antes da conferência." as="h2" data-part="missing-period">
      <template #actions>
        <RouterLink v-slot="{ navigate }" :to="uploadRoute" custom>
          <BaseButton variant="secondary" @click="navigate">{{ manual ? 'Voltar para o registro' : 'Voltar para o envio' }}</BaseButton>
        </RouterLink>
      </template>
    </BaseEmptyState>
    <BaseEmptyState v-else-if="previewError" :title="previewError.message" as="h2" data-part="preview-error">
      <template #actions>
        <BaseButton v-if="previewError.action === 'retry'" variant="secondary" @click="retryPreview">Tentar novamente</BaseButton>
        <BaseLink v-else-if="postingLink(previewError)" :to="postingLink(previewError)!">Abrir lançamento</BaseLink>
        <RouterLink v-else-if="actionLabel(previewError)" v-slot="{ navigate }" :to="actionRoute(previewError)" custom>
          <BaseButton variant="secondary" @click="navigate">{{ actionLabel(previewError) }}</BaseButton>
        </RouterLink>
      </template>
    </BaseEmptyState>
    <p v-if="review.loading.value" role="status" class="text-sm text-text-muted">Calculando a conferência...</p>

    <template v-if="preview">
      <ReviewSummaryCards :preview="preview" :confirmed="valueConfirmed" />
      <MissingValueNotice
        v-if="preview.missing_value.count > 0"
        v-model:confirmed="valueConfirmed"
        :missing="preview.missing_value"
        :revenue="preview.coverage.revenue.total"
      />
      <ReviewNotices v-model:same-sales="sameSales" :preview="preview" :revenue-route="manual ? uploadRoute : null" />
      <ConsumptionTable :rows="consumption" />
    </template>

    <BaseAlert v-if="confirmError" tone="danger" live data-part="confirm-error">
      <p>{{ confirmError.message }}</p>
      <div class="mt-2 flex flex-wrap gap-3">
        <BaseButton v-if="confirmError.action === 'retry'" variant="secondary" size="sm" @click="confirm">Tentar novamente</BaseButton>
        <BaseButton v-else-if="confirmError.action === 'recalculate'" variant="secondary" size="sm" @click="recalculate">
          Calcular de novo
        </BaseButton>
        <BaseLink v-else-if="postingLink(confirmError)" :to="postingLink(confirmError)!" size="sm">Abrir lançamento</BaseLink>
        <RouterLink v-else-if="actionLabel(confirmError)" v-slot="{ navigate }" :to="actionRoute(confirmError)" custom>
          <BaseButton variant="secondary" size="sm" @click="navigate">{{ actionLabel(confirmError) }}</BaseButton>
        </RouterLink>
      </div>
    </BaseAlert>

    <div class="flex flex-col-reverse gap-4 sm:flex-row sm:items-center sm:justify-between">
      <RouterLink v-slot="{ navigate }" :to="backRoute" custom>
        <BaseButton variant="secondary" size="sm" class="self-start" @click="navigate">Voltar</BaseButton>
      </RouterLink>
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:gap-4">
        <p data-part="confirm-note" class="text-xs text-text-muted">Confirmar grava o consumo esperado. Nada muda no estoque.</p>
        <BaseButton :leading-icon="Check" :disabled="!canConfirm" :loading="confirmation.confirming.value" @click="confirm">
          Confirmar lançamento
        </BaseButton>
      </div>
    </div>
  </section>
</template>
