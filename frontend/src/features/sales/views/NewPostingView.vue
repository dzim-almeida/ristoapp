<script setup lang="ts">
import { ArrowLeft, LoaderCircle } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseActionBar, BaseAlert, BaseButton, BaseConfirmDialog, BaseLink, BaseSegmentedControl, BaseSkeleton } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import ConsumptionTable from '../components/ConsumptionTable.vue'
import ManualEntryPanel from '../components/ManualEntryPanel.vue'
import ManualRevenueField from '../components/ManualRevenueField.vue'
import PairingBatchDialog from '../components/PairingBatchDialog.vue'
import PostingNotices from '../components/PostingNotices.vue'
import PostingResult from '../components/PostingResult.vue'
import PostingSummaryCards from '../components/PostingSummaryCards.vue'
import PostingUploadCard from '../components/PostingUploadCard.vue'
import ProductsTable from '../components/ProductsTable.vue'
import WholeText from '../components/WholeText.vue'
import { useNewPosting } from '../composables/useNewPosting'
import { MODE_OPTIONS, POSTING_ROUTE_NAME, SALES_HISTORY_ROUTE_NAME, SALES_ROUTE_NAME } from '../constants'
import type { ColumnMapping, PairingProduct } from '../types'
import { ignoredShare } from '../utils'

const router = useRouter()
const page = useTemplateRef<HTMLElement>('page')
const phone = useMediaQuery('(max-width: 639px)')

const {
  draft, importing, pairing, review, confirmation, mode, manual, setMode, today, periodProblem, periodSuggestion, check, question,
  products, counts, coverage, pending, unreadKeys, missingQuantities, preview, calculating, consumption, partial, sameSales,
  valueConfirmed, revenue, bar, canLaunch, launch, launchError, result, again, recalculate, cancel,
} = useNewPosting()

const sending = computed(() => confirmation.sending.value)
const canOpenPosting = computed(() => router.hasRoute(POSTING_ROUTE_NAME))
const hasContent = computed(() => draft.hasContent)

// --- what is on the screen ------------------------------------------------------------------------------
const showReview = computed(() => manual.value || (draft.imported !== null && !question.value && draft.pairing !== null))
// The manual entry without anything yet has nothing to sum up
const showCards = computed(() => showReview.value && (!manual.value || draft.manualLines.length > 0 || revenue.value !== null))
const missingProducts = computed(() =>
  valueConfirmed.value ? 0 : (preview.value?.missing_value.count ?? 0),
)
const ignoredValue = computed(() => (counts.value.ignored > 0 ? ignoredShare(products.value).value : null))
const overlaps = computed(() => preview.value?.overlaps ?? check.overlaps.value)
const overlapsTotal = computed(() => preview.value?.overlaps_total ?? check.overlaps.value.length)

type Tab = 'products' | 'consumption'
const tab = ref<Tab>('products')
const productCount = computed(() => (manual.value ? draft.manualLines.length : products.value.length))
const tabs = computed(() => [
  { value: 'products', label: `Produtos vendidos (${productCount.value})` },
  { value: 'consumption', label: `Consumo esperado (${preview.value?.items.length ?? 0})` },
])
const tableError = computed(() => {
  const error = review.error.value
  return error && (error.code === 'LINK_TARGET_INVALID' || error.code === 'DUPLICATED_LINE') ? error.message : null
})
/** A failed review, apart from the refusals the page already explains elsewhere. */
const reviewFailed = computed(() => {
  const error = review.error.value
  if (!error) return false
  return !['FILE_ALREADY_POSTED', 'PERIOD_INVALID', 'PERIOD_TOO_LONG', 'NOTHING_TO_POST', 'LINK_TARGET_INVALID', 'DUPLICATED_LINE', 'PRODUCT_NOT_LINKED'].includes(error.code)
})
/** What the consumption tab says instead of the table. */
const consumptionNotice = computed(() => {
  if (!draft.period || periodProblem.value) return 'Informe o período para ver o consumo esperado.'
  if (manual.value && draft.manualLines.length === 0) return 'Adicione os itens vendidos para ver o consumo esperado.'
  if (manual.value && missingQuantities.value > 0) return 'Informe as quantidades para ver o consumo esperado.'
  // An API before Sales 35 refuses a partial review (Sales 37 §7.2)
  if (review.error.value?.code === 'PRODUCT_NOT_LINKED') return 'Ligue todos os produtos para ver o consumo esperado.'
  if (partial.value && preview.value?.items.length === 0) return 'Ligue os produtos para ver o consumo esperado.'
  return null
})
const pendingText = computed(() => {
  if (!partial.value) return null
  return pending.value === 1
    ? 'Falta 1 produto a ligar: o consumo dele ainda não entra.'
    : `Faltam ${pending.value} produtos a ligar: o consumo deles ainda não entra.`
})

/** Said only while it is true of the field: not over another period, typed or from the missing days. */
const periodHint = computed(() => {
  const suggested = periodSuggestion.suggestion.value
  const chosen = draft.period
  return !chosen || (chosen.start === suggested?.start && chosen.end === suggested.end) ? periodSuggestion.hint.value : null
})

const subtitle = computed(() => {
  if (result.value) return 'Vendas lançadas.'
  return manual.value
    ? 'Digite o que foi vendido no período e lance. O estoque não muda.'
    : 'Envie o relatório do caixa, confira o faturamento e lance. O estoque não muda.'
})

// --- focus and position (§10) ---------------------------------------------------------------------------
const HEADER_PX = 64
function goTo(target: HTMLElement | null | undefined): void {
  if (!target) return
  if (target.tabIndex < 0) target.setAttribute('tabindex', '-1')
  target.focus({ preventScroll: true })
  const { top, bottom } = target.getBoundingClientRect()
  const bar = page.value?.querySelector('[data-part="posting-bar"]')?.getBoundingClientRect().top ?? window.innerHeight
  if (top < HEADER_PX || bottom > bar) target.scrollIntoView?.({ block: 'center' })
}
const find = (selector: string) => page.value?.querySelector<HTMLElement>(selector)

async function onChoose(file: File): Promise<void> {
  if (await importing.upload(file)) {
    await nextTick()
    // With the question open there is no review yet: the focus goes to it
    if (question.value) return goTo(find('[data-part="value-question"]'))
    // The review waits for the products: with many of them, longer than the upload
    await waitFor(() => showReview.value || pairing.loadError.value !== null)
    if (manual.value) return // switched meanwhile: the focus is of what he is doing now
    goTo(find('#review-title') ?? find('[data-part="pairing-error"]'))
  } else if (importing.feedback.value) {
    await nextTick()
    goTo(find('[data-part="upload"] [role="alert"]') ?? find('#upload-title'))
  }
}

/** The same file with other columns: its fields close with the new reading, which changes the revenue. */
async function onResend(mapping: ColumnMapping): Promise<void> {
  const refused = draft.refused !== null
  if (await importing.resend(mapping)) {
    await nextTick()
    if (question.value) return goTo(find('[data-part="value-question"]'))
    await waitFor(() => showCards.value || pairing.loadError.value !== null)
    goTo(find(refused ? '#review-title' : '[data-card="revenue"]') ?? find('[data-part="pairing-error"]'))
    return
  }
  await nextTick()
  goTo(find('[data-part="columns"] [aria-invalid="true"]') ?? find('[data-part="upload"] [role="alert"]') ?? find('[data-part="columns"] [role="combobox"]'))
}

async function onAnswer(meaning: 'unit' | 'total'): Promise<void> {
  if (!(await importing.answerValue(meaning))) return
  // The question is gone: the focus goes to what it decided, once the products are resolved
  await waitFor(() => showCards.value)
  goTo(find('[data-card="revenue"]'))
}

/** Waits for a condition of the screen, without a timer. */
function waitFor(condition: () => boolean): Promise<void> {
  return new Promise((resolve) => {
    if (condition()) return void nextTick(resolve)
    const stop = watch(condition, (met) => {
      if (!met) return
      stop()
      void nextTick(resolve)
    })
  })
}

const uploadCard = useTemplateRef<InstanceType<typeof PostingUploadCard>>('uploadCard')
async function informRevenue(): Promise<void> {
  tab.value = 'products'
  await nextTick()
  goTo(find('[data-part="revenue"] input'))
}
async function seeConsumption(): Promise<void> {
  tab.value = 'consumption'
  await nextTick()
  goTo(find('[data-part="review-tabs"] [role="radio"][aria-checked="true"]'))
}

// --- batches of the pairing -----------------------------------------------------------------------------
const batch = useTemplateRef<InstanceType<typeof PairingBatchDialog>>('batch')
const table = useTemplateRef<InstanceType<typeof ProductsTable>>('table')
async function confirmBatch(chosen: PairingProduct[], kind: 'ignore' | 'rest' | 'undo'): Promise<void> {
  await (kind === 'undo' ? pairing.undoMany(chosen) : pairing.ignoreMany(chosen))
  batch.value?.close()
  table.value?.focusFilter()
}
async function onAcceptAll(): Promise<void> {
  await pairing.acceptAll()
  table.value?.focusFilter()
}

// --- lançar e cancelar ------------------------------------------------------------------------------------
async function onLaunch(): Promise<void> {
  await launch()
  if (!launchError.value) return
  await nextTick()
  goTo(find('[data-part="launch-error"]'))
}

function onAgain(): void {
  tab.value = 'products'
  again()
  void nextTick(() => goTo(find('#upload-title')))
}

const asking = ref(false)
function onCancel(): void {
  if (hasContent.value) asking.value = true
  else cancel()
}
</script>

<template>
  <section ref="page" aria-labelledby="new-posting-title" class="flex min-w-0 flex-col gap-6">
    <header>
      <RouterLink v-slot="{ navigate }" :to="{ name: SALES_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" :disabled="sending" @click="navigate">Voltar para Vendas</BaseButton>
      </RouterLink>
      <h1 id="new-posting-title" class="mt-6 text-3xl font-bold tracking-tight text-text">Lançar vendas</h1>
      <p class="mt-1 text-sm text-text-muted">{{ subtitle }}</p>
    </header>

    <PostingResult v-if="result" :result="result" @again="onAgain" />

    <template v-else>
      <BaseSegmentedControl
        :model-value="mode"
        :options="MODE_OPTIONS"
        legend="Como lançar as vendas"
        wrap
        :block="phone"
        :disabled="sending"
        class="self-start max-sm:self-stretch"
        @update:model-value="setMode"
      />

      <PostingUploadCard
        ref="uploadCard"
        :manual="manual"
        :imported="draft.imported"
        :file="draft.file ?? draft.refused?.file ?? null"
        :refused="draft.refused"
        :reading="importing.reading.value"
        :answering="importing.answering.value"
        :answer-error="importing.answerError.value"
        :feedback="importing.feedback.value"
        :column-errors="importing.columnErrors.value"
        :period="draft.period"
        :today="today"
        :period-hint="periodHint"
        :period-error="periodProblem"
        :disabled="sending"
        :can-open-posting="canOpenPosting"
        @choose="onChoose"
        @resend="onResend"
        @answer="onAnswer"
        @update:period="draft.setPeriod"
      />

      <PostingNotices
        v-model:same-sales="sameSales"
        v-model:value-confirmed="valueConfirmed"
        :manual="manual"
        :imported="draft.imported"
        :preview="preview"
        :period="draft.period"
        :overlaps="overlaps"
        :overlaps-total="overlapsTotal"
        :revenue="revenue"
        :has-items="draft.manualLines.length > 0"
        @inform-revenue="informRevenue"
        @choose-column="uploadCard?.openColumns()"
        @see-consumption="seeConsumption"
      />

      <PostingSummaryCards
        v-if="showCards"
        :manual="manual"
        :revenue="revenue"
        :missing="missingProducts"
        :counts="counts"
        :coverage="coverage"
        :suggested="counts.suggested"
        :ignored-value="ignoredValue"
        :lines="draft.manualLines.length"
        :missing-quantities="missingQuantities"
        :consumption="preview?.summary.consumption_value ?? null"
        :items="preview?.summary.items ?? 0"
        :calculating="calculating"
      />

      <p v-if="!manual && draft.imported && !question && draft.pairing === null && pairing.loading.value" role="status" class="text-sm text-text-muted">
        Carregando os produtos…
      </p>
      <BaseAlert v-if="!manual && pairing.loadError.value" tone="danger" live data-part="pairing-error">
        <div class="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p>{{ pairing.loadError.value }}</p>
          <BaseButton variant="secondary" size="sm" class="shrink-0" @click="pairing.load">Tentar de novo</BaseButton>
        </div>
      </BaseAlert>

      <section v-if="showReview" aria-labelledby="review-title" class="flex min-w-0 flex-col gap-4">
        <div>
          <h2 id="review-title" tabindex="-1" class="text-sm font-bold text-text outline-none">{{ manual ? '2. Informe o que foi vendido' : '2. Confira' }}</h2>
          <p class="mt-1 text-xs text-text-muted">
            {{
              manual
                ? 'Busque os pratos e itens de revenda e digite a quantidade de cada um.'
                : 'O que você liga fica salvo na hora e vale para os próximos relatórios.'
            }}
          </p>
        </div>
        <div data-part="review-tabs">
          <BaseSegmentedControl v-model="tab" :options="tabs" legend="O que conferir" tone="brand" wrap :block="phone" />
        </div>

        <template v-if="tab === 'products'">
          <BaseAlert v-if="tableError" tone="danger" live data-part="table-error">{{ tableError }}</BaseAlert>
          <template v-if="manual">
            <ManualRevenueField :model-value="draft.manualRevenue" @update:model-value="draft.setManualRevenue" />
            <ManualEntryPanel />
          </template>
          <template v-else>
            <BaseAlert v-if="pairing.acceptError.value" tone="danger" live>{{ pairing.acceptError.value }}</BaseAlert>
            <BaseAlert v-if="pairing.ignoreError.value" tone="danger" live>{{ pairing.ignoreError.value }}</BaseAlert>
            <BaseAlert v-if="pairing.undoError.value" tone="danger" live>{{ pairing.undoError.value }}</BaseAlert>
            <ProductsTable
              ref="table"
              :key="draft.imported?.file.uploaded_at"
              :products="products"
              :unread-keys="unreadKeys"
              :busy-keys="pairing.busyKeys.value"
              :row-errors="pairing.rowErrors.value"
              :accepting="pairing.accepting.value"
              :ignoring="pairing.ignoring.value"
              :undoing="pairing.undoing.value"
              @link="pairing.link"
              @unlink="pairing.unlink"
              @accept="pairing.accept"
              @accept-all="onAcceptAll"
              @ignore="pairing.ignore"
              @ignore-many="(chosen, rest) => batch?.ask(chosen, rest ? 'rest' : 'ignore')"
              @undo-many="(chosen) => batch?.ask(chosen, 'undo')"
            />
          </template>
        </template>

        <div v-else data-part="consumption" class="flex flex-col gap-3" :aria-busy="calculating || undefined">
          <p v-if="consumptionNotice" data-part="consumption-notice" class="text-sm text-text-muted">{{ consumptionNotice }}</p>
          <BaseAlert v-else-if="reviewFailed" tone="danger" live data-part="consumption-failed">
            <div class="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
              <p>Não foi possível calcular o consumo esperado. Nada foi gravado.</p>
              <BaseButton variant="secondary" size="sm" class="shrink-0" @click="recalculate">Tentar de novo</BaseButton>
            </div>
          </BaseAlert>
          <div v-else-if="!preview" role="status" aria-label="Calculando o consumo esperado" class="flex flex-col gap-3">
            <BaseSkeleton width="w-64" />
            <BaseSkeleton shape="block" />
          </div>
          <template v-else>
            <p v-if="pendingText" data-part="pending-consumption" class="text-sm font-medium text-amber">{{ pendingText }}</p>
            <p data-part="consumption-total" class="text-sm text-text-body">
              <strong class="text-text">{{ formatMoney(preview.summary.consumption_value) }}</strong> esperados pelas fichas
            </p>
            <div :class="['transition-opacity motion-reduce:transition-none', calculating && 'opacity-60']">
              <ConsumptionTable :rows="consumption" />
            </div>
          </template>
        </div>
      </section>

      <BaseAlert v-if="launchError" tone="danger" live :scroll="false" tabindex="-1" class="outline-none" data-part="launch-error">
        <div class="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p>{{ launchError.message }}</p>
          <BaseLink v-if="launchError.history" :to="{ name: SALES_HISTORY_ROUTE_NAME }" size="sm" class="shrink-0">Ver Vendas</BaseLink>
          <BaseLink
            v-else-if="launchError.postingId && canOpenPosting"
            :to="{ name: POSTING_ROUTE_NAME, params: { postingId: launchError.postingId } }"
            size="sm"
            class="shrink-0"
          >
            Abrir lançamento
          </BaseLink>
        </div>
      </BaseAlert>

      <div data-part="posting-bar" class="sticky bottom-4 z-10">
        <BaseActionBar :sticky="false" label="Lançamento das vendas">
          <template #start>
            <BaseButton variant="secondary" :disabled="sending" @click="onCancel">Cancelar</BaseButton>
          </template>
          <template #status><WholeText :text="bar.text" /></template>
          <template #end>
            <!-- The icon gives the spinner a place beside the text, which stays readable while it saves -->
            <BaseButton :disabled="!canLaunch || sending" :loading="sending" :leading-icon="sending ? LoaderCircle : undefined" @click="onLaunch">
              {{ sending ? 'Lançando…' : 'Lançar vendas' }}
            </BaseButton>
          </template>
        </BaseActionBar>
      </div>

      <PairingBatchDialog
        ref="batch"
        :revenue-percent="coverage.revenue.percent"
        :loading="pairing.ignoring.value || pairing.undoing.value"
        @confirm="confirmBatch"
      />
      <BaseConfirmDialog
        v-model:open="asking"
        title="Cancelar este lançamento?"
        confirm-label="Cancelar lançamento"
        cancel-label="Continuar lançando"
        @confirm="cancel"
      >
        <p>O arquivo e os itens digitados saem da tela. O que você já ligou continua salvo.</p>
      </BaseConfirmDialog>
    </template>
  </section>
</template>
