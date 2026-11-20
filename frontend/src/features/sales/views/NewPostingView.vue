<script setup lang="ts">
import { ArrowLeft, ArrowRight } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseAlert, BaseButton, BaseLink } from '@/shared/components'

import ColumnsForm from '../components/ColumnsForm.vue'
import FileDropzone from '../components/FileDropzone.vue'
import OverlapNotice from '../components/OverlapNotice.vue'
import PeriodForm from '../components/PeriodForm.vue'
import PostingStepper from '../components/PostingStepper.vue'
import SkippedRowsDialog from '../components/SkippedRowsDialog.vue'
import { useImportFile } from '../composables/useImportFile'
import { usePeriodCheck } from '../composables/usePeriodCheck'
import { useSalesStatus } from '../composables/useSalesStatus'
import { PAIRING_ROUTE_NAME, POSTING_ROUTE_NAME, SALES_ROUTE_NAME } from '../constants'
import { usePostingDraftStore } from '../store'
import type { PostingNotice } from '../types'
import { addDays, localDay, suggestPeriod } from '../utils'

const STEPS = ['Envio', 'Pareamento', 'Conferência', 'Confirmação']

const router = useRouter()
const draft = usePostingDraftStore()
const importing = useImportFile()
const status = useSalesStatus()

// The steps after this one send the admin back here after a reload (usePostingDraftGuard)
const routerState = router.options.history.state
const notice = ref<string | null>(typeof routerState?.salesNotice === 'string' ? routerState.salesNotice : null)
if (notice.value) router.options.history.replace(router.currentRoute.value.fullPath, { ...routerState, salesNotice: null })

// --- period: the browser's days (decision 22) ------------------------------------------------------
const today = ref(localDay(new Date()))
const suggestion = computed(() => suggestPeriod(status.data.value?.posted_until ?? null, today.value))
const suggestedText = computed(() => {
  const period = suggestion.value
  if (!period) return null
  const [, month, day] = period.start.split('-')
  return `Sugerido a partir do último lançamento: de ${day}/${month} até ontem.`
})
// The suggestion fills an empty period once
watch(
  suggestion,
  (period) => {
    if (period && draft.period === null) draft.setPeriod(period)
  },
  { immediate: true },
)
const period = computed(() => draft.period)
const check = usePeriodCheck(period, today)

// --- file ------------------------------------------------------------------------------------------
const rows = computed(() => draft.imported?.rows.length ?? 0)
const productsRead = computed(() => `${rows.value} ${rows.value === 1 ? 'produto lido' : 'produtos lidos'}`)
const canOpenPosting = computed(() => router.hasRoute(POSTING_ROUTE_NAME))

const dayMonth = (iso: string) => {
  const moment = new Date(iso)
  return `${String(moment.getDate()).padStart(2, '0')}/${String(moment.getMonth() + 1).padStart(2, '0')}`
}
const reversedText = (notice: PostingNotice) =>
  `Este arquivo já foi lançado em ${dayMonth(notice.confirmed_at)} e estornado em ${dayMonth(notice.reversed_at)} (${notice.code}).`

// --- footer ------------------------------------------------------------------------------------------
const canContinue = computed(() => draft.hasImport && check.valid.value && !importing.reading.value)

function clear(): void {
  draft.reset()
  importing.clearFeedback()
  // The suggestion fills the period again: only the upload is gone
  if (suggestion.value) draft.setPeriod(suggestion.value)
}

function cancel(): void {
  draft.reset()
  importing.clearFeedback()
  void router.push({ name: SALES_ROUTE_NAME })
}

// The pairing arrives with Sales 12: until then the screen stays (D4 of Sales 10)
function next(): void {
  if (canContinue.value && router.hasRoute(PAIRING_ROUTE_NAME)) void router.push({ name: PAIRING_ROUTE_NAME })
}
</script>

<template>
  <section aria-labelledby="new-posting-title" class="flex flex-col gap-6">
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: SALES_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Vendas</BaseButton>
      </RouterLink>
      <h1 id="new-posting-title" class="mt-6 text-3xl font-bold tracking-tight text-text">Novo Lançamento</h1>
      <p class="mt-1 text-sm text-text-muted">
        Envie o relatório de vendas por produto do caixa (CSV ou Excel) ou registre as quantidades manualmente. Você confere o efeito
        no estoque antes de confirmar.
      </p>
    </div>

    <BaseAlert v-if="notice" tone="warning" live data-part="draft-lost">{{ notice }}</BaseAlert>
    <PostingStepper :steps="STEPS" :current="1" />

    <section aria-labelledby="file-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-6">
      <div>
        <h2 id="file-title" class="text-sm font-bold text-text">Arquivo do relatório</h2>
        <p class="text-xs text-text-muted">Relatório de vendas por produto gerado pelo caixa. PDF não é aceito.</p>
      </div>
      <FileDropzone
        :file="draft.imported?.file ?? null"
        :products-count="rows"
        :reading="importing.reading.value && !draft.imported"
        :error="importing.feedback.value?.message ?? null"
        :error-list="importing.feedback.value?.list ?? []"
        @choose="importing.upload"
      >
        <template v-if="importing.feedback.value?.postingId && canOpenPosting" #error-action>
          <BaseLink :to="{ name: POSTING_ROUTE_NAME, params: { postingId: importing.feedback.value.postingId } }" size="sm">
            Abrir lançamento
          </BaseLink>
        </template>
      </FileDropzone>
      <SkippedRowsDialog v-if="draft.imported" :rows="draft.imported.skipped" />
      <BaseAlert v-for="reversed in draft.imported?.reversed_postings ?? []" :key="reversed.posting_id" data-part="reversed-notice">
        {{ reversedText(reversed) }}
      </BaseAlert>
    </section>

    <section v-if="draft.imported" aria-labelledby="columns-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-6">
      <div>
        <h2 id="columns-title" class="text-sm font-bold text-text">Colunas do relatório</h2>
        <p class="text-xs text-text-muted">
          Diga qual coluna é o código, o nome e a quantidade do produto. O sistema guarda essa escolha para os próximos envios.
        </p>
      </div>
      <ColumnsForm
        :columns="draft.imported.columns"
        :disabled="importing.reading.value"
        :errors="importing.columnErrors.value"
        @change="importing.resend"
      />
    </section>

    <section aria-labelledby="period-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-6">
      <div>
        <h2 id="period-title" class="text-sm font-bold text-text">Período das vendas</h2>
        <p class="text-xs text-text-muted">O arquivo não traz as datas. Informe o período que o relatório cobre.</p>
      </div>
      <PeriodForm
        :period="draft.period"
        :max="addDays(today, 1)"
        :suggested="suggestedText"
        :error="check.error.value"
        @update:period="draft.setPeriod"
      />
      <OverlapNotice v-if="draft.period" :period="draft.period" :overlaps="check.overlaps.value" />
    </section>

    <div class="flex flex-col gap-3">
      <div class="flex flex-col-reverse gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div class="flex items-center gap-4">
          <BaseButton variant="secondary" size="sm" @click="cancel">Cancelar</BaseButton>
          <BaseButton variant="ghost" size="sm" @click="clear">Limpar</BaseButton>
        </div>
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:gap-4">
          <p v-if="draft.imported" data-part="products-read" class="text-xs font-bold text-text">{{ productsRead }}</p>
          <BaseButton :trailing-icon="ArrowRight" :disabled="!canContinue" @click="next">Continuar para o pareamento</BaseButton>
        </div>
      </div>
      <!-- Decision 9: nothing of the upload is kept by the browser -->
      <p data-part="reload-warning" class="text-xs text-text-muted">
        Os dados do envio ficam só nesta página. Se você recarregar, envie o arquivo de novo.
      </p>
    </div>
  </section>
</template>
