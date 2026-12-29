<script setup lang="ts">
import { ArrowLeft, ArrowRight } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseAlert, BaseButton, BaseConfirmDialog, BaseEmptyState } from '@/shared/components'

import CoverageCard from '../components/CoverageCard.vue'
import PairingTable from '../components/PairingTable.vue'
import PostingStepper from '../components/PostingStepper.vue'
import { usePairing } from '../composables/usePairing'
import { usePostingDraftGuard } from '../composables/usePostingDraftGuard'
import { NEW_POSTING_ROUTE_NAME, REVIEW_ROUTE_NAME } from '../constants'
import type { PairingProduct } from '../types'
import { formatPercent } from '../utils'

const STEPS = ['Envio', 'Pareamento', 'Conferência', 'Confirmação']

const router = useRouter()
// After a reload the upload is gone: back to it with the notice (Sales 11 §9.9)
const hasDraft = usePostingDraftGuard()
const pairing = usePairing()

// The links are saved on the server: coming back resolves again (§10)
onMounted(() => {
  if (hasDraft) void pairing.load()
})

const pending = computed(() => pairing.counts.value.pending + pairing.counts.value.suggested)
const pendingText = computed(() =>
  pending.value === 0
    ? 'Tudo pareado. Você pode continuar.'
    : `Ligue ou ignore ${pending.value === 1 ? 'o produto pendente' : `os ${pending.value} produtos pendentes`} para continuar.`,
)

// --- batches (Sales 17 D5, Sales 19 D5): ignoring or undoing many always asks first ------------------

type BatchKind = 'ignore' | 'rest' | 'undo'
/** The batch waiting for the confirmation: the selection, "Ignorar restantes" or "Desfazer selecionados". */
const batch = ref<{ products: PairingProduct[]; kind: BatchKind } | null>(null)
const batchOpen = computed({
  get: () => batch.value !== null,
  set: (open) => {
    if (!open) batch.value = null
  },
})
const batchSize = computed(() => batch.value?.products.length ?? 0)
const batchTitle = computed(() => {
  const size = batchSize.value
  if (batch.value?.kind === 'undo') return size === 1 ? 'Desfazer 1 vínculo?' : `Desfazer ${size} vínculos?`
  if (batch.value?.kind === 'rest') return size === 1 ? 'Ignorar o produto restante?' : `Ignorar os ${size} produtos restantes?`
  return size === 1 ? 'Ignorar 1 produto?' : `Ignorar ${size} produtos?`
})
const CONFIRM_LABELS: Record<BatchKind, string> = { ignore: 'Ignorar selecionados', rest: 'Ignorar restantes', undo: 'Desfazer selecionados' }
/** Rows whose recipe suggestion stops counting (Sales 17 D1). */
const withRecipeSuggestion = computed(() => (batch.value?.products ?? []).filter((product) => product.suggestion?.kind === 'recipe').length)
// Ignoring never changes the coverage: an ignored row is not covered, as a pending one
const coverageText = computed(() => {
  const revenue = pairing.coverage.value.revenue.percent
  return revenue === null ? null : `A cobertura da receita continua em ${formatPercent(revenue)}.`
})

function askIgnore(products: PairingProduct[], rest: boolean): void {
  if (products.length > 0) batch.value = { products, kind: rest ? 'rest' : 'ignore' }
}

function askUndo(products: PairingProduct[]): void {
  if (products.length > 0) batch.value = { products, kind: 'undo' }
}

async function confirmBatch(): Promise<void> {
  if (!batch.value) return
  const { products, kind } = batch.value
  await (kind === 'undo' ? pairing.undoMany(products) : pairing.ignoreMany(products))
  batch.value = null
}

// The review arrives with Sales 14: until then the screen stays (D4 of Sales 10)
function next(): void {
  if (pending.value === 0 && router.hasRoute(REVIEW_ROUTE_NAME)) void router.push({ name: REVIEW_ROUTE_NAME })
}
</script>

<template>
  <section aria-labelledby="pairing-title" class="flex flex-col gap-6">
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: NEW_POSTING_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para o envio</BaseButton>
      </RouterLink>
      <h1 id="pairing-title" class="mt-6 text-3xl font-bold tracking-tight text-text">Pareamento dos Produtos</h1>
      <p class="mt-1 text-sm text-text-muted">
        Ligue cada produto do relatório a uma ficha técnica, a um insumo de revenda ou a "Ignorar". O que você liga fica salvo na
        hora, mesmo que saia sem confirmar.
      </p>
    </div>
    <PostingStepper :steps="STEPS" :current="2" />

    <BaseEmptyState v-if="pairing.loadError.value" :title="pairing.loadError.value" as="h2">
      <template #actions>
        <BaseButton variant="secondary" @click="pairing.load">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>
    <template v-else-if="pairing.products.value.length > 0">
      <CoverageCard :coverage="pairing.coverage.value" :counts="pairing.counts.value" :products="pairing.products.value" />
      <BaseAlert v-if="pairing.acceptError.value" tone="danger" live>{{ pairing.acceptError.value }}</BaseAlert>
      <BaseAlert v-if="pairing.ignoreError.value" tone="danger" live>{{ pairing.ignoreError.value }}</BaseAlert>
      <BaseAlert v-if="pairing.undoError.value" tone="danger" live>{{ pairing.undoError.value }}</BaseAlert>
      <PairingTable
        :products="pairing.products.value"
        :busy-keys="pairing.busyKeys.value"
        :row-errors="pairing.rowErrors.value"
        :accepting="pairing.accepting.value"
        :ignoring="pairing.ignoring.value"
        :undoing="pairing.undoing.value"
        @link="pairing.link"
        @unlink="pairing.unlink"
        @accept="pairing.accept"
        @accept-all="pairing.acceptAll"
        @ignore="pairing.ignore"
        @ignore-many="askIgnore"
        @undo-many="askUndo"
      />
    </template>
    <p v-else-if="pairing.loading.value" class="text-sm text-text-muted" role="status">Carregando o pareamento...</p>

    <div class="flex flex-col-reverse gap-4 sm:flex-row sm:items-center sm:justify-between">
      <RouterLink v-slot="{ navigate }" :to="{ name: NEW_POSTING_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" class="self-start" @click="navigate">Voltar</BaseButton>
      </RouterLink>
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:gap-4">
        <p data-part="pending-text" class="text-xs text-text-body">{{ pendingText }}</p>
        <BaseButton :trailing-icon="ArrowRight" :disabled="pending > 0 || pairing.products.value.length === 0" @click="next">
          Continuar para a conferência
        </BaseButton>
      </div>
    </div>

    <BaseConfirmDialog
      v-model:open="batchOpen"
      :title="batchTitle"
      :confirm-label="CONFIRM_LABELS[batch?.kind ?? 'ignore']"
      :loading="pairing.ignoring.value || pairing.undoing.value"
      tone="neutral"
      @confirm="confirmBatch"
    >
      <ul v-if="batch?.kind === 'undo'" data-part="batch-consequences" class="flex list-disc flex-col gap-1 pl-5">
        <li>{{ batchSize === 1 ? 'O produto volta a Pendentes, com a sugestão do sistema.' : 'Os produtos voltam a Pendentes, com a sugestão do sistema.' }}</li>
        <li>{{ batchSize === 1 ? 'Até ser ligado de novo, fica fora da cobertura.' : 'Até serem ligados de novo, ficam fora da cobertura.' }}</li>
      </ul>
      <ul v-else data-part="batch-consequences" class="flex list-disc flex-col gap-1 pl-5">
        <li>{{ batchSize === 1 ? 'Ele não entra na comparação' : 'Eles não entram na comparação' }}, neste e nos próximos lançamentos.</li>
        <li v-if="withRecipeSuggestion > 0">
          {{ withRecipeSuggestion === 1 ? '1 tem sugestão de ficha, que deixa de valer.' : `${withRecipeSuggestion} têm sugestão de ficha, que deixa de valer.` }}
        </li>
        <li v-if="coverageText">{{ coverageText }}</li>
        <li>{{ batchSize === 1 ? 'Você pode desfazer na aba Ignorados.' : 'Você pode desfazer cada um na aba Ignorados.' }}</li>
      </ul>
    </BaseConfirmDialog>
  </section>
</template>
