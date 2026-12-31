<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'

import { BaseButton, BaseLink, ImportFileUpload } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { ImportFeedback } from '../composables/useImportFile'
import { POSTING_ROUTE_NAME } from '../constants'
import type { RefusedUpload } from '../store'
import type { ColumnMapping, ImportColumns, ImportResult, PostingPeriod } from '../types'
import ColumnsForm from './ColumnsForm.vue'
import PeriodForm from './PeriodForm.vue'
import ValueQuestion from './ValueQuestion.vue'

const {
  manual,
  imported,
  file,
  refused,
  reading,
  answering,
  answerError,
  feedback,
  columnErrors,
  period,
  today,
  periodHint,
  periodError,
  disabled = false,
  canOpenPosting = false,
} = defineProps<{
  manual: boolean
  imported: ImportResult | null
  file: File | null
  refused: RefusedUpload | null
  reading: boolean
  answering: 'unit' | 'total' | null
  answerError: string | null
  feedback: ImportFeedback | null
  columnErrors: Partial<Record<keyof ColumnMapping, string>>
  period: PostingPeriod | null
  today: string
  periodHint: string | null
  periodError: string | null
  /** While the posting is sent. */
  disabled?: boolean
  canOpenPosting?: boolean
}>()

const emit = defineEmits<{
  choose: [file: File]
  resend: [mapping: ColumnMapping]
  answer: [meaning: 'unit' | 'total']
  'update:period': [period: PostingPeriod | null]
}>()

const rows = computed(() => imported?.rows.length ?? 0)
const contents = computed(() => {
  if (!imported) return undefined
  const products = `${rows.value} ${rows.value === 1 ? 'produto' : 'produtos'}`
  const total = imported.total_revenue
  return total === null || total === undefined ? products : `${products} · ${formatMoney(total)}`
})
const question = computed(() => (manual ? null : (imported?.value_question ?? null)))

// --- columns (Sales 37 §8.3) ----------------------------------------------------------------------------
const COLUMN_NAMES = [
  ['code_column', 'código'],
  ['name_column', 'nome'],
  ['quantity_column', 'quantidade'],
] as const
/** What the server did not recognize of the three required ones. */
const missing = computed(() => (refused ? COLUMN_NAMES.filter(([field]) => !refused.detected[field]).map(([, name]) => name) : []))
const missingText = computed(() => {
  const names = missing.value
  if (names.length === 0) return 'Não reconhecemos as colunas deste relatório.'
  if (names.length === 1) return `Não reconhecemos a coluna de ${names[0]} deste relatório.`
  return `Não reconhecemos as colunas de ${names.slice(0, -1).join(', ')} e ${names.at(-1)} deste relatório.`
})
const refusedColumns = computed<ImportColumns | null>(() => {
  if (!refused) return null
  const found = refused.detected
  return {
    headers: refused.headers,
    code: found.code_column ?? '',
    name: found.name_column ?? '',
    quantity: found.quantity_column ?? '',
    price: found.price_column ?? null,
    total: found.total_column ?? null,
    source: 'detected',
    value_confirmed: false,
  }
})
/** "Ver colunas usadas" and "Escolher outra coluna" open the fields of the file read. */
const showColumns = ref(false)
watch(
  () => imported?.file.uploaded_at,
  () => (showColumns.value = false),
)

const root = useTemplateRef<HTMLElement>('root')
const columnsTitle = useTemplateRef<HTMLElement>('columnsTitle')
watch(
  () => refused,
  async (next) => {
    if (!next) return
    await nextTick()
    columnsTitle.value?.focus()
  },
)

async function openColumns(): Promise<void> {
  showColumns.value = true
  await nextTick()
  root.value?.querySelector<HTMLElement>('[data-part="columns"]')?.scrollIntoView?.({ block: 'nearest' })
  root.value?.querySelector<HTMLElement>('[data-part="columns"] [role="combobox"]')?.focus()
}
defineExpose({ openColumns })
</script>

<template>
  <section ref="root" aria-labelledby="upload-title" data-part="upload" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-4 sm:p-6">
    <div :class="!manual && 'flex flex-col gap-6 xl:flex-row xl:items-start'">
      <div v-if="!manual" class="flex min-w-0 flex-1 flex-col gap-4">
        <div>
          <h2 id="upload-title" tabindex="-1" class="text-sm font-bold text-text outline-none">
            {{ imported ? 'Relatório do caixa' : '1. Envie o relatório' }}
          </h2>
          <p class="mt-1 text-xs text-text-muted">
            {{
              imported
                ? 'Enviou o arquivo errado? Troque aqui: o que você já ligou continua salvo.'
                : 'Relatório de vendas por produto, em CSV ou Excel (.xlsx). PDF não é aceito.'
            }}
          </p>
        </div>
        <ImportFileUpload
          :file="file"
          :contents="contents"
          :reading="reading"
          :disabled="disabled || reading"
          :error="feedback?.message ?? ''"
          :error-list="feedback?.list"
          reading-text="Lendo o relatório…"
          @choose="emit('choose', $event)"
        >
          <template v-if="feedback?.postingId && canOpenPosting" #error-action>
            <BaseLink :to="{ name: POSTING_ROUTE_NAME, params: { postingId: feedback.postingId } }" size="sm">Abrir lançamento</BaseLink>
          </template>
        </ImportFileUpload>
      </div>

      <div :class="manual ? 'flex max-w-xl flex-col gap-3' : 'flex flex-col gap-3 xl:w-96'">
        <div>
          <h2 :id="manual ? 'upload-title' : undefined" :tabindex="manual ? -1 : undefined" class="text-sm font-bold text-text outline-none">{{ manual ? '1. Período das vendas' : 'Período das vendas' }}</h2>
          <p class="mt-1 text-xs text-text-muted">
            {{ manual ? 'Informe o período que as quantidades cobrem.' : 'O relatório não traz as datas. Informe os dias que ele cobre.' }}
          </p>
        </div>
        <PeriodForm
          class="mt-1"
          :period="period"
          :max="today"
          :suggested="periodHint"
          :error="periodError"
          @update:period="emit('update:period', $event)"
        />
      </div>
    </div>

    <div v-if="!manual && refusedColumns" data-part="columns" class="flex flex-col gap-3 border-t border-divider pt-4">
      <div>
        <h3 ref="columnsTitle" tabindex="-1" class="text-sm font-bold text-text outline-none">Diga quais são as colunas</h3>
        <p data-part="missing-columns" class="mt-1 text-sm text-text-body" aria-live="polite">
          {{ missingText }}<template v-if="missing.length === 3"> Confira se é o relatório de vendas por produto.</template>
        </p>
      </div>
      <ColumnsForm :columns="refusedColumns" pick :disabled="disabled || reading" :errors="columnErrors" @change="emit('resend', $event)" />
    </div>

    <template v-else-if="!manual && imported">
      <ValueQuestion v-if="question" data-part="value-question" tabindex="-1" class="outline-none" :question="question" :answering="answering" :error="answerError" @answer="emit('answer', $event)" />
      <div v-if="!showColumns">
        <BaseButton variant="ghost" size="sm" class="-ml-3" :aria-expanded="false" @click="openColumns">
          {{ question ? 'Escolher outra coluna' : 'Ver colunas usadas' }}
        </BaseButton>
      </div>
      <div v-else data-part="columns" class="flex flex-col gap-3 border-t border-divider pt-4">
        <ColumnsForm
          :columns="imported.columns"
          :disabled="disabled || reading || answering !== null"
          :errors="columnErrors"
          @change="emit('resend', $event)"
        />
        <div>
          <BaseButton variant="ghost" size="sm" class="-ml-3" :aria-expanded="true" @click="showColumns = false">Esconder colunas</BaseButton>
        </div>
      </div>
    </template>
  </section>
</template>
