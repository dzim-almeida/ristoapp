<script setup lang="ts">
import { ArrowLeft, Info } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useMediaQuery } from '@vueuse/core'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSegmentedControl, BaseSkeleton } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import ConsumptionTable from '../components/ConsumptionTable.vue'
import PendingOverlaps from '../components/PendingOverlaps.vue'
import PostingHeader from '../components/PostingHeader.vue'
import PostingResultCards from '../components/PostingResultCards.vue'
import ReversePostingDialog from '../components/ReversePostingDialog.vue'
import SoldProductsTable from '../components/SoldProductsTable.vue'
import WholeText from '../components/WholeText.vue'
import { useConfirmOverlap } from '../composables/useConfirmOverlap'
import { useConfirmValue } from '../composables/useConfirmValue'
import { usePosting } from '../composables/usePosting'
import { POSTING_FAILED, POSTING_GONE, SALES_ROUTE_NAME, TAB_QUERY } from '../constants'
import type { Overlap } from '../types'
import { focusWhenFree, formatDateAt, toConsumptionRows } from '../utils'

const route = useRoute()
const postingId = computed(() => String(route.params.postingId ?? ''))
const query = usePosting(postingId)
const posting = computed(() => query.data.value ?? null)

const errorText = computed(() => {
  if (!query.isError.value) return null
  return toApiError(query.error.value).code === 'POSTING_NOT_FOUND' ? POSTING_GONE : POSTING_FAILED
})
const notFound = computed(() => errorText.value === POSTING_GONE)

// --- tabs (Sales 42 §5) ------------------------------------------------------------------------------
const router = useRouter()
const phone = useMediaQuery('(max-width: 639px)')
const tab = computed({
  get: () => (route.query[TAB_QUERY] === 'consumo' ? 'consumo' : 'produtos'),
  set: (next: string) => {
    const { [TAB_QUERY]: _tab, ...rest } = route.query
    void router.replace({ query: next === 'consumo' ? { ...rest, [TAB_QUERY]: next } : rest })
  },
})
const tabs = computed(() => [
  { value: 'produtos', label: `Produtos vendidos (${posting.value?.products.length ?? 0})` },
  { value: 'consumo', label: `Consumo esperado (${posting.value?.items.length ?? 0})` },
])

// --- cancellation (Sales 21) ------------------------------------------------------------------------
const cancelling = ref(false)
const notice = ref<{ tone: 'success' | 'info' | 'warning'; text: string; count?: number } | null>(null)
/** Every action here takes its own button away: the title takes the focus. */
const focusTitle = () => focusWhenFree(() => document.getElementById('posting-title'))
/** Floats and leaves: what was confirmed is already written on the page. */
function done(text: string): void {
  notice.value = { tone: 'success', text, count: (notice.value?.count ?? 0) + 1 }
  focusTitle()
}
const cancelTarget = computed(() =>
  posting.value
    ? {
        id: posting.value.id,
        code: posting.value.code,
        period_start: posting.value.period_start,
        period_end: posting.value.period_end,
        items_count: posting.value.items.length,
      }
    : null,
)

function onReversed(reversed: { code: string }): void {
  notice.value = { tone: 'info', text: `Lançamento ${reversed.code} cancelado. O estoque não mudou.` }
  focusTitle()
}

// The cancellation already reloaded ['sales'] (useReversePosting): the posting is read again
function onGone(text: string): void {
  notice.value = { tone: 'warning', text }
}

// --- repeated periods (Sales 29 §8.3) ----------------------------------------------------------------
const pairs = useConfirmOverlap()

async function declare(overlap: Overlap): Promise<void> {
  if (!posting.value) return
  const { id, code } = posting.value
  const failure = await pairs.confirm(id, overlap.posting_id)
  if (failure) notice.value = { tone: 'warning', text: failure }
  else done(`Confirmado: ${code} e ${overlap.code} são vendas diferentes.`)
}

// --- revenue of part of the products (Sales 32 §8.4) -------------------------------------------------
const values = useConfirmValue()

async function confirmRevenue(): Promise<void> {
  if (!posting.value) return
  const { id, code } = posting.value
  const failure = await values.confirm(id)
  if (failure) notice.value = { tone: 'warning', text: failure }
  else done(`Faturamento de ${code} confirmado.`)
}

const pendingText = computed(() => {
  const current = posting.value
  if (!current?.value_pending) return null
  const revenue = formatMoney(current.coverage.revenue.total)
  return current.missing_value_products === 1
    ? `1 produto deste lançamento está sem valor de venda. O faturamento de ${revenue} não inclui esse produto.`
    : `${current.missing_value_products} produtos deste lançamento estão sem valor de venda. O faturamento de ${revenue} não inclui esses produtos.`
})
const consumption = computed(() => (posting.value ? toConsumptionRows(posting.value.items) : []))
const confirmedText = computed(() => {
  const current = posting.value
  if (!current?.value_confirmed_at) return null
  const count = current.missing_value_products
  return `Faturamento confirmado por ${current.value_confirmed_by_name} em ${formatDateAt(current.value_confirmed_at)}, com ${count} ${count === 1 ? 'produto' : 'produtos'} sem valor.`
})

// The title exists only with the posting: before it (loading, error) the section has a name of its own
const reversalText = computed(() => {
  const reversal = posting.value?.reversal
  if (!reversal) return null
  // The justification may already end the sentence (V10): no double period
  const reason = /[.!?…]$/.test(reversal.reason) ? reversal.reason : `${reversal.reason}.`
  return `Cancelado em ${formatDateAt(reversal.reversed_at)} por ${reversal.reversed_by_name}. Justificativa: ${reason}`
})
</script>

<template>
  <section
    :aria-labelledby="posting && !errorText ? 'posting-title' : undefined"
    :aria-label="posting && !errorText ? undefined : 'Lançamento'"
    class="flex flex-col gap-6"
  >
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: SALES_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Vendas</BaseButton>
      </RouterLink>
    </div>

    <BaseEmptyState v-if="errorText" :title="errorText" as="h1" data-part="posting-error">
      <template #actions>
        <RouterLink v-if="notFound" v-slot="{ navigate }" :to="{ name: SALES_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" @click="navigate">Voltar para Vendas</BaseButton>
        </RouterLink>
        <BaseButton v-else variant="secondary" @click="query.refetch()">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>

    <template v-else-if="posting">
      <PostingHeader :posting="posting" @cancel="cancelling = true" />
      <BaseAlert
        v-if="notice"
        :key="notice.count"
        :tone="notice.tone === 'info' ? 'neutral' : notice.tone"
        :floating="notice.tone === 'success'"
        :icon="notice.tone === 'info' ? Info : undefined"
        live
        data-part="notice"
      >
        {{ notice.text }}
      </BaseAlert>
      <BaseAlert v-if="reversalText" tone="neutral" data-part="reversed">{{ reversalText }}</BaseAlert>
      <template v-if="posting.status === 'confirmed'">
        <PendingOverlaps :posting="posting" :busy="pairs.confirming.value" @confirm="declare" />
        <BaseAlert v-if="pendingText" tone="warning" title="Faturamento a confirmar" data-part="value-pending">
          <!-- Under the text on a phone, where the actions slot would squeeze it -->
          <div class="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
            <WholeText :text="pendingText" />
            <BaseButton variant="secondary" size="sm" class="shrink-0" :loading="values.confirming.value" @click="confirmRevenue">
              O faturamento está certo
            </BaseButton>
          </div>
        </BaseAlert>
        <BaseAlert v-if="posting.coverage.revenue.percent === null" tone="neutral" :icon="Info" live data-part="no-value">
          Este lançamento não tem faturamento. Para incluir, cancele e lance de novo com o valor.
        </BaseAlert>
      </template>
      <p v-if="confirmedText" data-part="value-confirmed" class="text-sm text-text-muted">{{ confirmedText }}</p>
      <PostingResultCards :posting="posting" />
      <div data-part="content-tabs" class="flex flex-col gap-3">
        <BaseSegmentedControl v-model="tab" :options="tabs" legend="Conteúdo do lançamento" tone="brand" wrap :block="phone" class="self-start max-sm:self-stretch" />
        <!-- About the content, and nothing to do: a line, not a box above the figures -->
        <p v-if="!reversalText" data-part="no-write-off" class="text-xs text-text-muted">
          Este lançamento não mudou o estoque. O consumo esperado é o que as fichas do dia pedem para esses produtos.
        </p>
      </div>
      <SoldProductsTable
        v-if="tab === 'produtos'"
        :products="posting.products"
        :items="posting.items"
        :manual="posting.source === 'manual'"
      />
      <ConsumptionTable v-else :rows="consumption" />
      <ReversePostingDialog v-if="cancelTarget" v-model:open="cancelling" :posting="cancelTarget" @reversed="onReversed" @gone="onGone" />
    </template>

    <div v-else role="status" aria-label="Carregando o lançamento" class="flex flex-col gap-4">
      <BaseSkeleton width="w-80" height="h-9" />
      <div class="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div v-for="card in 4" :key="card" data-part="loading-card"><BaseSkeleton width="w-full" height="h-24" /></div>
      </div>
      <div data-part="loading-table"><BaseSkeleton width="w-full" height="h-64" /></div>
    </div>
  </section>
</template>
